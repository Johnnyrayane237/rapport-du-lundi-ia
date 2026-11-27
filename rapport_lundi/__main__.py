"""Le programme du lundi : python -m rapport_lundi

Il enchaîne les étapes dans l'ordre et affiche ce qu'il fait :
lecture -> contrôles -> calculs -> commentaire vérifié -> rapport HTML -> fichiers Power BI -> envoi.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime
from pathlib import Path

import pandas as pd

from . import commentaire, controles, envoi, export_powerbi, generer_donnees, indicateurs, rapport_html

RACINE = Path(__file__).resolve().parent.parent


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="Rapport du lundi qui se vérifie tout seul")
    p.add_argument("--donnees", default=str(RACINE / "donnees" / "ventes.csv"), help="fichier des ventes (CSV)")
    p.add_argument("--semaine", help="lundi de la semaine à analyser (AAAA-MM-JJ) ; par défaut, la dernière semaine complète")
    p.add_argument("--generer-demo", action="store_true", help="recrée d'abord les ventes fictives de démonstration")
    p.add_argument("--sans-ia", action="store_true", help="n'appelle pas l'IA : commentaire écrit par les règles")
    p.add_argument("--sortie", default=str(RACINE / "sortie"), help="dossier des résultats")
    a = p.parse_args(argv)

    config = json.loads((RACINE / "config.json").read_text(encoding="utf-8"))
    lundi = date.fromisoformat(a.semaine) if a.semaine else generer_donnees.derniere_semaine_complete()
    sortie = Path(a.sortie)
    sortie.mkdir(parents=True, exist_ok=True)

    if a.generer_demo:
        ventes = generer_donnees.generer(config["regions"], lundi, config["nb_semaines_historique"])
        Path(a.donnees).parent.mkdir(parents=True, exist_ok=True)
        ventes.to_csv(a.donnees, index=False, encoding="utf-8")
        print(f"0. Données de démonstration recréées ({len(ventes)} lignes)")

    ventes = pd.read_csv(a.donnees, dtype={"code_postal": "string", "id_commande": "string"})
    print(f"1. Lecture : {len(ventes)} lignes dans {Path(a.donnees).name}")

    propres, anomalies = controles.controler(ventes, config)
    print(f"2. Contrôles : {len(anomalies)} anomalies, {len(propres)} lignes propres")
    for t, n in anomalies["type"].value_counts().items():
        print(f"   - {t} : {n}")

    ind = indicateurs.calculer(propres, lundi)
    if ind["semaine"]["commandes"] == 0:
        print(f"Aucune commande pour la semaine du {lundi:%d/%m/%Y} : rapport non produit.")
        return 1
    print(f"3. Calculs : semaine {ind['numero_semaine']}, {commentaire.euros(ind['semaine']['ca'])} HT, "
          f"{ind['semaine']['commandes']} commandes")

    ind["impact"] = indicateurs.impact_controles(ind, anomalies)
    if ind["impact"]["ecart"]:
        print(f"   Sans contrôle : {commentaire.euros(ind['impact']['ca_brut'])} "
              f"({commentaire.pct(ind['impact']['variation_brute'])}), erreur évitée : "
              f"{commentaire.euros(ind['impact']['ecart'])}")

    faits = commentaire.faits(ind, anomalies)
    com = commentaire.rediger(faits, config, utiliser_ia=not a.sans_ia)
    for ligne in com["journal"]:
        print(f"   · {ligne}")
    print(f"4. Commentaire : {'IA, vérifié' if com['source'] == 'ia' else 'règles fixes'} "
          f"({com['chiffres_verifies']} chiffres contrôlés)")

    html = rapport_html.generer(ind, anomalies, com, config, faits)
    nom = f"rapport-{lundi.isocalendar().year}-S{ind['numero_semaine']:02d}.html"
    (sortie / nom).write_text(html, encoding="utf-8")
    (sortie / "dernier-rapport.html").write_text(html, encoding="utf-8")
    print(f"5. Rapport : sortie/{nom}")

    fichiers = export_powerbi.exporter(propres, anomalies, ind, sortie / "powerbi")
    print(f"6. Power BI : {len(fichiers)} fichiers dans sortie/powerbi")

    (sortie / "resume.json").write_text(json.dumps(
        {"produit_le": datetime.now().isoformat(timespec="seconds"), "faits": faits,
         "commentaire": com}, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print("7. " + envoi.envoyer(f"Rapport du lundi · semaine {ind['numero_semaine']}", html, com["texte"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
