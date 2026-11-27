"""Les chiffres du rapport sont-ils justes ? On les vérifie sur un exemple calculable à la main."""

from datetime import date

import pandas as pd

from rapport_lundi.indicateurs import calculer, variation_pct

LUNDI = date(2026, 11, 16)


def ventes():
    # Semaine précédente : 2 commandes, 1 000 € en tout. Semaine analysée : 3 commandes, 1 200 €.
    lignes = [
        ("P1", "2026-11-10", "Ouest", 600.0), ("P2", "2026-11-12", "Est", 400.0),
        ("S1", "2026-11-16", "Ouest", 500.0), ("S2", "2026-11-18", "Ouest", 400.0),
        ("S3", "2026-11-22", "Est", 300.0),  # dimanche : fait encore partie de la semaine
    ]
    df = pd.DataFrame(lignes, columns=["id_commande", "date", "region", "montant_ht"])
    df["date"] = pd.to_datetime(df["date"])
    df["categorie"] = "Appliques"
    return df


def test_variation_pct():
    assert variation_pct(1200, 1000) == 20.0
    assert variation_pct(900, 1000) == -10.0
    assert variation_pct(5, 0) is None          # pas de division par zéro


def test_chiffres_de_la_semaine():
    ind = calculer(ventes(), LUNDI)
    assert ind["numero_semaine"] == 47
    assert ind["semaine"] == {"ca": 1200.0, "commandes": 3, "panier": 400.0}
    assert ind["precedente"] == {"ca": 1000.0, "commandes": 2, "panier": 500.0}
    assert ind["variations"] == {"ca": 20.0, "commandes": 50.0, "panier": -20.0}


def test_regions():
    ind = calculer(ventes(), LUNDI)
    par_region = {r["region"]: r for r in ind["regions"]}
    assert par_region["Ouest"]["ca"] == 900.0 and par_region["Ouest"]["variation"] == 50.0
    assert par_region["Est"]["ca"] == 300.0 and par_region["Est"]["variation"] == -25.0
    assert ind["regions"][0]["region"] == "Ouest"   # triées de la plus forte à la plus faible


def test_historique_ne_depasse_pas_la_semaine_analysee():
    df = ventes()
    df.loc[len(df)] = ["F1", pd.Timestamp("2026-11-25"), "Ouest", 999.0, "Appliques"]
    ind = calculer(df, LUNDI)
    assert [h["numero"] for h in ind["historique"]] == [46, 47]


def test_l_erreur_evitee_recompte_le_fichier_brut():
    from rapport_lundi.indicateurs import impact_controles
    ind = calculer(ventes(), LUNDI)                      # 1 200 € propres, 1 000 € la semaine d'avant
    anomalies = pd.DataFrame([
        {"type": "Doublon", "action": "Retirée", "montant_brut": 500.0, "date_brute": "2026-11-16"},
        {"type": "Montant incohérent", "action": "Exclue du calcul, à vérifier", "montant_brut": 30000.0, "date_brute": "2026-11-17"},
        {"type": "Code postal vide", "action": "Gardée, fiche à compléter", "montant_brut": 99.0, "date_brute": "2026-11-17"},
        {"type": "Champ vide", "action": "Exclue du calcul, à compléter", "montant_brut": 70.0, "date_brute": None},
    ])
    imp = impact_controles(ind, anomalies)
    assert imp["ca_brut"] == 31700.0                     # la vente gardée et la ligne sans date ne s'ajoutent pas
    assert imp["ecart"] == 30500.0
    assert imp["variation_brute"] == 3070.0
    assert imp["causes"][0] == {"type": "Montant incohérent", "montant": 30000.0, "lignes": 1}
