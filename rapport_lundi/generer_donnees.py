"""Génère des ventes fictives réalistes pour la démonstration.

Les données couvrent plusieurs semaines complètes (du lundi au dimanche).
Dans la dernière semaine, on glisse volontairement les erreurs qu'on trouve
dans de vrais fichiers : doublons, champs vides, montant mal saisi, quantité négative.
Le tirage est reproductible grâce à une graine fixe.
"""

from __future__ import annotations

import random
from datetime import date, datetime, timedelta

import pandas as pd

TYPES = ["Hôtel", "Restaurant", "Cabinet", "Atelier", "Boutique", "Studio", "Agence", "Maison", "Café", "Librairie"]
NOMS = ["Martin", "Bernard", "Dubois", "Moreau", "Laurent", "Simon", "Michel", "Lefèvre", "Leroy", "Roux",
        "David", "Bertrand", "Morel", "Fournier", "Girard", "Bonnet", "Dupont", "Lambert", "Fontaine", "Rousseau",
        "Vincent", "Muller", "Faure", "André", "Mercier", "Blanc", "Guérin", "Boyer", "Garnier", "Chevalier",
        "François", "Legrand", "Gauthier", "Garcia", "Perrin", "Robin", "Clément", "Morin", "Nicolas", "Henry"]

# catégorie : (probabilité, prix mini, prix maxi, quantité mini, quantité maxi)
CATEGORIES = {
    "Suspensions": (0.20, 89, 349, 1, 2),
    "Appliques": (0.25, 39, 149, 1, 3),
    "Lampadaires": (0.08, 119, 429, 1, 1),
    "Ampoules LED": (0.30, 4.9, 19.9, 4, 24),
    "Accessoires": (0.17, 9, 59, 1, 6),
}
POIDS_REGIONS = {"Île-de-France": 0.32, "Nord": 0.17, "Est": 0.18, "Ouest": 0.17, "Sud": 0.16}


def derniere_semaine_complete(aujourd_hui: date | None = None) -> date:
    """Renvoie le lundi de la dernière semaine complète (du lundi au dimanche) avant aujourd'hui."""
    aujourd_hui = aujourd_hui or date.today()
    lundi_courant = aujourd_hui - timedelta(days=aujourd_hui.weekday())
    return lundi_courant - timedelta(days=7)


def generer(regions: dict[str, list[str]], lundi_derniere: date, nb_semaines: int = 8, graine: int = 42) -> pd.DataFrame:
    """Crée les commandes de `nb_semaines` semaines, la dernière commençant le lundi `lundi_derniere`."""
    hasard = random.Random(graine)
    clients = [f"{t} {n}" for t in TYPES for n in NOMS]
    hasard.shuffle(clients)
    clients = clients[:400]
    region_client = {c: hasard.choices(list(POIDS_REGIONS), weights=POIDS_REGIONS.values())[0] for c in clients}
    cp_client = {c: hasard.choice(regions[region_client[c]]) + f"{hasard.randint(0, 999):03d}" for c in clients}

    lignes = []
    numero = 10000
    premier_lundi = lundi_derniere - timedelta(weeks=nb_semaines - 1)
    for s in range(nb_semaines):
        lundi = premier_lundi + timedelta(weeks=s)
        derniere = s == nb_semaines - 1
        # Une activité qui monte doucement, avec du bruit.
        nb = int(380 + 4 * s + hasard.gauss(0, 9))
        # La dernière semaine, la région Est décroche (la tendance que le rapport doit faire ressortir).
        poids = {c: (0.55 if derniere and region_client[c] == "Est" else 1.0) for c in clients}
        for _ in range(nb):
            client = hasard.choices(clients, weights=poids.values())[0]
            jour = lundi + timedelta(days=hasard.choices(range(7), weights=[18, 19, 19, 18, 17, 6, 3])[0])
            cat = hasard.choices(list(CATEGORIES), weights=[v[0] for v in CATEGORIES.values()])[0]
            _, pmin, pmax, qmin, qmax = CATEGORIES[cat]
            pu = round(hasard.uniform(pmin, pmax), 2)
            q = hasard.randint(qmin, qmax)
            numero += 1
            lignes.append({
                "id_commande": f"CMD-{numero}",
                "date": jour.isoformat(),
                "client": client,
                "code_postal": cp_client[client],
                "region": region_client[client],
                "categorie": cat,
                "quantite": q,
                "prix_unitaire_ht": pu,
                "montant_ht": round(q * pu, 2),
            })

    df = pd.DataFrame(lignes)
    return _glisser_erreurs(df, lundi_derniere, hasard)


def _glisser_erreurs(df: pd.DataFrame, lundi_derniere: date, hasard: random.Random) -> pd.DataFrame:
    """Ajoute dans la dernière semaine les erreurs typiques d'un vrai fichier de ventes."""
    derniere = df.index[df["date"] >= lundi_derniere.isoformat()].tolist()
    choix = hasard.sample(derniere, 9)
    df = df.copy()
    df["code_postal"] = df["code_postal"].astype("object")
    df["region"] = df["region"].astype("object")
    # 3 codes postaux vides : la commande est juste, mais la fiche client est à compléter.
    for i in choix[0:3]:
        df.at[i, "code_postal"] = None
    # 1 région vide : le script la retrouve grâce au code postal.
    df.at[choix[3], "region"] = None
    # 1 quantité négative (un retour saisi comme une vente).
    df.at[choix[4], "quantite"] = -2
    df.at[choix[4], "montant_ht"] = round(-2 * df.at[choix[4], "prix_unitaire_ht"], 2)
    # 1 montant saisi cent fois trop grand (virgule oubliée).
    df.at[choix[5], "montant_ht"] = round(df.at[choix[5], "montant_ht"] * 100, 2)
    # 1 date vide.
    df.at[choix[6], "date"] = None
    # 2 commandes importées deux fois.
    doublons = df.loc[choix[7:9]]
    df = pd.concat([df, doublons], ignore_index=True)
    return df.sort_values("id_commande", kind="stable").reset_index(drop=True)


if __name__ == "__main__":
    import json
    from pathlib import Path

    racine = Path(__file__).resolve().parent.parent
    config = json.loads((racine / "config.json").read_text(encoding="utf-8"))
    lundi = derniere_semaine_complete()
    ventes = generer(config["regions"], lundi, config["nb_semaines_historique"])
    chemin = racine / "donnees" / "ventes.csv"
    ventes.to_csv(chemin, index=False, encoding="utf-8")
    print(f"{len(ventes)} lignes écrites dans {chemin} (dernière semaine : {lundi:%d/%m/%Y}) · {datetime.now():%H:%M}")
