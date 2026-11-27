"""Les contrôles trouvent-ils chaque erreur, et font-ils la bonne chose avec ?"""

import pandas as pd

from rapport_lundi.controles import controler

CONFIG = {
    "colonnes_obligatoires": ["id_commande", "date", "client", "categorie",
                              "quantite", "prix_unitaire_ht", "montant_ht"],
    "regions": {"Ouest": ["29", "35", "44", "49", "56"], "Est": ["51", "54", "57", "67", "68"]},
    "seuils": {"ecart_montant_tolere": 0.02},
}


def vente(id_commande, **modifs):
    """Une commande correcte ; on change seulement ce que le test veut abîmer."""
    ligne = {"id_commande": id_commande, "date": "2026-11-16", "client": "Atelier Test",
             "code_postal": "35000", "region": "Ouest", "categorie": "Appliques",
             "quantite": 2, "prix_unitaire_ht": 50.0, "montant_ht": 100.0}
    ligne.update(modifs)
    return ligne


def lancer(*lignes):
    ventes = pd.DataFrame(list(lignes)).astype({"code_postal": "string"})
    return controler(ventes, CONFIG)


def test_une_vente_correcte_ne_declenche_rien():
    propres, anomalies = lancer(vente("A1"))
    assert len(propres) == 1 and anomalies.empty


def test_le_doublon_est_retire_une_seule_fois():
    propres, anomalies = lancer(vente("A1"), vente("A1"), vente("A2"))
    assert list(propres["id_commande"]) == ["A1", "A2"]
    assert list(anomalies["type"]) == ["Doublon"]


def test_le_code_postal_vide_garde_la_vente_et_la_signale():
    propres, anomalies = lancer(vente("A1", code_postal=None, region=None))
    assert len(propres) == 1                       # la vente compte dans le chiffre d'affaires
    assert propres.loc[0, "region"] == "Inconnue"
    assert anomalies.loc[0, "action"] == "Gardée, fiche à compléter"


def test_la_region_vide_est_retrouvee_par_le_code_postal():
    propres, anomalies = lancer(vente("A1", code_postal="67000", region=None))
    assert propres.loc[0, "region"] == "Est"
    assert anomalies.loc[0, "action"] == "Région retrouvée : Est"


def test_la_quantite_negative_est_exclue():
    propres, anomalies = lancer(vente("A1", quantite=-2, montant_ht=-100.0), vente("A2"))
    assert list(propres["id_commande"]) == ["A2"]
    assert anomalies.loc[0, "type"] == "Valeur impossible"


def test_le_montant_incoherent_est_exclu():
    # 2 × 50 € = 100 €, mais 10 000 € ont été saisis (virgule oubliée).
    propres, anomalies = lancer(vente("A1", montant_ht=10000.0))
    assert propres.empty
    assert anomalies.loc[0, "type"] == "Montant incohérent"


def test_un_centime_d_arrondi_est_tolere():
    propres, anomalies = lancer(vente("A1", prix_unitaire_ht=33.333, quantite=3, montant_ht=100.0))
    assert len(propres) == 1 and anomalies.empty


def test_la_date_vide_est_exclue_et_nommee():
    propres, anomalies = lancer(vente("A1", date=None))
    assert propres.empty
    assert anomalies.loc[0, "detail"] == "Champ manquant : date"
