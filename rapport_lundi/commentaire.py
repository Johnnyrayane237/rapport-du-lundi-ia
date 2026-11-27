"""Étape 3 : le commentaire de l'IA, vérifié chiffre par chiffre.

Le risque d'une IA qui commente des chiffres : elle peut en inventer un.
La parade, en trois temps :
1. l'IA ne reçoit QUE des chiffres déjà calculés par le script (la liste des « faits ») ;
2. on extrait chaque nombre de son texte et on vérifie qu'il figure dans les faits ;
3. si un seul nombre est inconnu, le texte est rejeté. Après deux refus, ou sans IA,
   un commentaire écrit par des règles fixes prend le relais. Le rapport part toujours.
"""

from __future__ import annotations

import json
import os
import re

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
        "septembre", "octobre", "novembre", "décembre"]


# ---------- Mise en forme française ----------
def euros(x: float) -> str:
    """48250.5 -> '48 251 €' (espace fine insécable entre les milliers)."""
    return f"{x:,.0f}".replace(",", " ") + " €"


def pct(x: float | None) -> str:
    if x is None:
        return "n.c."
    # «   » = espace fine insécable : le « % » ne passe jamais seul à la ligne.
    return ("+" if x > 0 else "−" if x < 0 else "") + f"{abs(x):.1f}".replace(".", ",") + " %"


# ---------- Les faits : tout ce que l'IA a le droit de citer ----------
def faits(ind: dict, anomalies) -> dict:
    s, v = ind["semaine"], ind["variations"]
    regions = [r for r in ind["regions"] if r["variation"] is not None and r["region"] != "Inconnue"]
    baisse = min(regions, key=lambda r: r["variation"])
    hausse = max(regions, key=lambda r: r["variation"])
    l, d = ind["lundi"], ind["dimanche"]
    par_type = anomalies["type"].value_counts().to_dict() if len(anomalies) else {}
    f = {
        "periode": f"du {l.day} au {d.day} {MOIS[d.month - 1]} {d.year}",
        "numero_semaine": int(ind["numero_semaine"]),
        "chiffre_affaires_ht": euros(s["ca"]),
        "variation_chiffre_affaires": pct(v["ca"]),
        "commandes": s["commandes"],
        "variation_commandes": pct(v["commandes"]),
        "panier_moyen_ht": euros(s["panier"]),
        "variation_panier_moyen": pct(v["panier"]),
        "plus_forte_baisse": {"region": baisse["region"], "variation": pct(baisse["variation"]),
                              "chiffre_affaires_ht": euros(baisse["ca"])},
        "plus_forte_hausse": {"region": hausse["region"], "variation": pct(hausse["variation"]),
                              "chiffre_affaires_ht": euros(hausse["ca"])},
        "regions": {r["region"]: pct(r["variation"]) for r in regions},
        "anomalies_total": int(len(anomalies)),
        "anomalies_par_type": {k: int(n) for k, n in par_type.items()},
        "lignes_exclues_du_calcul": int(anomalies["action"].str.startswith(("Retirée", "Exclue")).sum()) if len(anomalies) else 0,
    }
    imp = ind.get("impact")
    if imp and imp["ecart"]:
        f["chiffre_affaires_sans_controle"] = euros(imp["ca_brut"])
        f["variation_sans_controle"] = pct(imp["variation_brute"])
        f["erreur_ecartee_ht"] = euros(imp["ecart"])
    return f


# ---------- La vérification ----------
NOMBRE = re.compile(r"\d+(?:[\s  ]\d{3})*(?:,\d+)?")


def nombres(texte: str) -> list[float]:
    """Tous les nombres écrits dans un texte : '48 251 €' -> 48251.0 ; '−6,2 %' -> 6.2."""
    return [float(re.sub(r"[\s  ]", "", n).replace(",", ".")) for n in NOMBRE.findall(texte)]


def autorises(f: dict) -> set[float]:
    """Les nombres que le texte a le droit de contenir : ceux des faits, et rien d'autre."""
    return set(nombres(json.dumps(f, ensure_ascii=False)))


def verifier(texte: str, f: dict) -> list[float]:
    """Renvoie la liste des nombres inventés (vide = texte accepté)."""
    ok = autorises(f)
    return [n for n in nombres(texte) if n not in ok]


LIBELLES = {
    "periode": "Période", "numero_semaine": "Numéro de semaine", "chiffre_affaires_ht": "Chiffre d'affaires HT",
    "variation_chiffre_affaires": "Variation du chiffre d'affaires", "commandes": "Nombre de commandes",
    "variation_commandes": "Variation des commandes", "panier_moyen_ht": "Panier moyen HT",
    "variation_panier_moyen": "Variation du panier moyen", "plus_forte_baisse": "Plus forte baisse",
    "plus_forte_hausse": "Plus forte hausse", "regions": "Variation par région", "region": "région",
    "variation": "variation", "anomalies_total": "Anomalies trouvées", "anomalies_par_type": "Anomalies",
    "lignes_exclues_du_calcul": "Lignes retirées ou exclues", "chiffre_affaires_sans_controle":
    "Chiffre d'affaires du fichier brut", "variation_sans_controle": "Variation du fichier brut",
    "erreur_ecartee_ht": "Erreurs écartées par les contrôles",
}


def sources(f: dict, prefixe: str = "") -> dict[float, list[str]]:
    """Pour chaque nombre autorisé, la ou les lignes des faits d'où il vient."""
    trouve: dict[float, list[str]] = {}
    for cle, valeur in f.items():
        libelle = LIBELLES.get(cle, cle)
        libelle = f"{prefixe} · {libelle}" if prefixe else libelle
        if isinstance(valeur, dict):
            sous = sources(valeur, libelle)
        else:
            sous = {n: [f"{libelle} : {valeur}"] for n in nombres(str(valeur))}
        for n, origines in sous.items():
            trouve.setdefault(n, []).extend(origines)
    return trouve


# Pour l'affichage : le nombre avec son signe et son unité (« −2,2 % », « 83 957 € »).
NOMBRE_AFFICHE = re.compile(r"[+−-]?" + NOMBRE.pattern + "(?:[   ]?[%€])?")


def annoter(texte: str, f: dict) -> list[tuple[str, list[str] | None]]:
    """Découpe le texte en morceaux : (texte, None) ou (nombre, ses origines ; liste vide = inventé)."""
    origines, morceaux, debut = sources(f), [], 0
    for m in NOMBRE_AFFICHE.finditer(texte):
        morceaux.append((texte[debut:m.start()], None))
        valeur = nombres(m.group())[0]
        morceaux.append((m.group(), origines.get(valeur, [])))
        debut = m.end()
    morceaux.append((texte[debut:], None))
    return [m for m in morceaux if m[0]]


# ---------- Le commentaire de secours, écrit par des règles fixes ----------
def commentaire_regles(f: dict) -> str:
    b, h = f["plus_forte_baisse"], f["plus_forte_hausse"]
    lignes = [
        f"Semaine {f['numero_semaine']} ({f['periode']}) : {f['chiffre_affaires_ht']} de chiffre d'affaires HT, "
        f"{f['variation_chiffre_affaires']} par rapport à la semaine précédente.",
        f"{f['commandes']} commandes ({f['variation_commandes']}), panier moyen de {f['panier_moyen_ht']} "
        f"({f['variation_panier_moyen']}).",
        f"Plus forte baisse : {b['region']} ({b['variation']}, {b['chiffre_affaires_ht']}). "
        f"Plus forte hausse : {h['region']} ({h['variation']}).",
        f"{f['anomalies_total']} anomalies trouvées dans le fichier, dont {f['lignes_exclues_du_calcul']} lignes "
        f"retirées ou exclues du calcul.",
    ]
    if "erreur_ecartee_ht" in f:
        lignes.append(f"Sans ces contrôles, le fichier brut aurait affiché {f['chiffre_affaires_sans_controle']} "
                      f"({f['variation_sans_controle']}) : {f['erreur_ecartee_ht']} d'erreurs écartées.")
    lignes += [
        "À faire : vérifier les lignes exclues et compléter les fiches clients signalées.",
    ]
    return "\n".join(lignes)


# ---------- Le commentaire de l'IA ----------
CONSIGNE = """Tu rédiges le commentaire du rapport de ventes du lundi pour l'équipe commerciale de {entreprise}.
Règles absolues :
- Écris exactement {nb} lignes courtes, en français simple, sans titre ni puce ni mise en forme.
- N'utilise QUE les nombres présents dans les faits fournis, recopiés à l'identique (même arrondi, même format).
  N'ajoute aucun calcul, aucune moyenne, aucun nombre nouveau. Écris les autres quantités en toutes lettres si besoin.
- Commence par l'essentiel : le chiffre d'affaires et sa variation. Explique ensuite ce qui a le plus bougé.
- Mentionne les anomalies du fichier et ce qu'il faut faire.
- Reste factuel : ne suppose aucune cause qui ne figure pas dans les faits."""


def commentaire_ia(f: dict, config: dict, client=None) -> str:
    """Demande à Claude un commentaire à partir des faits. Lève une exception en cas de problème."""
    import anthropic

    client = client or anthropic.Anthropic()  # la clé vient de la variable ANTHROPIC_API_KEY
    reponse = client.beta.messages.create(
        model=config["ia"]["modele"],
        max_tokens=2000,
        output_config={"effort": config["ia"]["effort"]},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",  # si le modèle refuse, l'API relance la demande sur un autre modèle
        system=CONSIGNE.format(entreprise=config["entreprise"], nb=config["ia"]["nb_lignes"]),
        messages=[{"role": "user", "content": "Faits de la semaine (JSON) :\n" + json.dumps(f, ensure_ascii=False, indent=2)}],
    )
    if reponse.stop_reason == "refusal":
        raise RuntimeError("le modèle a refusé de répondre")
    return "\n".join(b.text for b in reponse.content if b.type == "text").strip()


def rediger(f: dict, config: dict, utiliser_ia: bool = True, client=None) -> dict:
    """Le commentaire final : celui de l'IA s'il passe la vérification, sinon celui des règles."""
    journal, rejets = [], []
    if utiliser_ia and (client or os.environ.get("ANTHROPIC_API_KEY")):
        for essai in range(1, config["ia"]["essais_max"] + 1):
            try:
                texte = commentaire_ia(f, config, client)
            except Exception as e:  # réseau, clé invalide, refus… le rapport doit partir quand même
                journal.append(f"Essai {essai} : échec de l'appel ({type(e).__name__})")
                break
            inventes = verifier(texte, f)
            if not inventes:
                return {"texte": texte, "source": "ia", "chiffres_verifies": len(nombres(texte)),
                        "journal": journal, "rejets": rejets}
            journal.append(f"Essai {essai} : rejeté, nombres absents des faits : {inventes}")
            rejets.append({"essai": essai, "texte": texte, "inventes": inventes})
    else:
        journal.append("IA non utilisée (pas de clé ANTHROPIC_API_KEY ou option --sans-ia)")
    texte = commentaire_regles(f)
    return {"texte": texte, "source": "regles", "chiffres_verifies": len(nombres(texte)),
            "journal": journal, "rejets": rejets}
