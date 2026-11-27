"""Étape 1 : contrôler les ventes AVANT de calculer quoi que ce soit.

Principe : on ne cache jamais une erreur. Chaque ligne douteuse est soit retirée,
soit exclue du calcul, soit gardée avec un signalement, et chaque décision est
écrite dans la liste des anomalies, avec le numéro de commande et la raison.
"""

from __future__ import annotations

import pandas as pd

# Une anomalie = une ligne de cette table.
# montant_brut et date_brute gardent la valeur d'origine : elles servent à chiffrer « l'erreur évitée ».
COLONNES_ANOMALIES = ["type", "id_commande", "detail", "action", "montant_brut", "date_brute"]


def eur(x: float) -> str:
    """41616.0 -> '41 616,00 €' : les montants des anomalies, écrits à la française."""
    return f"{x:,.2f}".replace(",", " ").replace(".", ",").replace("-", "−") + " €"


def controler(ventes: pd.DataFrame, config: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Renvoie (ventes propres, anomalies trouvées)."""
    df = ventes.copy()
    anomalies: list[dict] = []

    def noter(type_, lignes: pd.DataFrame, detail, action):
        for _, l in lignes.iterrows():
            anomalies.append({"type": type_, "id_commande": l.get("id_commande"),
                              "detail": detail(l) if callable(detail) else detail, "action": action,
                              "montant_brut": l.get("montant_ht"), "date_brute": l.get("date")})

    # 1. Doublons : la même commande importée deux fois. On garde la première.
    doublons = df[df.duplicated(subset="id_commande", keep="first")]
    noter("Doublon", doublons, "Commande présente deux fois dans le fichier", "Retirée")
    df = df.drop(doublons.index)

    # 2. Champs indispensables vides : sans date ou sans montant, la commande ne peut pas compter.
    obligatoires = config["colonnes_obligatoires"]
    vides = df[df[obligatoires].isna().any(axis=1)]
    noter("Champ vide", vides,
          lambda l: "Champ manquant : " + ", ".join(c for c in obligatoires if pd.isna(l[c])),
          "Exclue du calcul, à compléter")
    df = df.drop(vides.index)

    # 3. Région vide : on la retrouve grâce aux deux premiers chiffres du code postal.
    dept_vers_region = {d: r for r, depts in config["regions"].items() for d in depts}
    sans_region = df[df["region"].isna() & df["code_postal"].notna()]
    for i, l in sans_region.iterrows():
        region = dept_vers_region.get(str(l["code_postal"]).zfill(5)[:2])
        df.at[i, "region"] = region if region else "Inconnue"
        anomalies.append({"type": "Région vide", "id_commande": l["id_commande"],
                          "detail": f"Code postal {l['code_postal']}",
                          "action": f"Région retrouvée : {region}" if region else "Classée « Inconnue »",
                          "montant_brut": l["montant_ht"], "date_brute": l["date"]})

    # 4. Code postal vide : la vente est juste, on la garde, mais la fiche client est à compléter.
    sans_cp = df[df["code_postal"].isna()]
    noter("Code postal vide", sans_cp, lambda l: f"Client : {l['client']}", "Gardée, fiche à compléter")
    df.loc[sans_cp.index, "region"] = df.loc[sans_cp.index, "region"].fillna("Inconnue")

    # 5. Quantité ou montant négatif ou nul : souvent un retour saisi comme une vente.
    negatifs = df[(df["quantite"] <= 0) | (df["montant_ht"] <= 0)]
    noter("Valeur impossible", negatifs,
          lambda l: f"Quantité {l['quantite']:g}, montant {eur(l['montant_ht'])}".replace("-", "−"),
          "Exclue du calcul, à vérifier")
    df = df.drop(negatifs.index)

    # 6. Montant incohérent : il doit être égal à quantité × prix unitaire.
    ecart = (df["montant_ht"] - df["quantite"] * df["prix_unitaire_ht"]).abs()
    incoherents = df[ecart > config["seuils"]["ecart_montant_tolere"]]
    noter("Montant incohérent", incoherents,
          lambda l: (f"Saisi {eur(l['montant_ht'])} au lieu de "
                     f"{eur(l['quantite'] * l['prix_unitaire_ht'])} (quantité × prix)"),
          "Exclue du calcul, à vérifier")
    df = df.drop(incoherents.index)

    df["date"] = pd.to_datetime(df["date"])
    return df.reset_index(drop=True), pd.DataFrame(anomalies, columns=COLONNES_ANOMALIES)
