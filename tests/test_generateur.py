"""Les données de démonstration sont-elles reproductibles, et les pièges bien glissés ?"""

from datetime import date

from rapport_lundi.controles import controler
from rapport_lundi.generer_donnees import derniere_semaine_complete, generer

REGIONS = {"Île-de-France": ["75", "77", "78", "91", "92", "93", "94", "95"],
           "Nord": ["59", "62", "80"], "Est": ["51", "54", "57", "67", "68"],
           "Ouest": ["29", "35", "44", "49", "56"], "Sud": ["06", "13", "31", "34", "83"]}
CONFIG = {"regions": REGIONS, "seuils": {"ecart_montant_tolere": 0.02},
          "colonnes_obligatoires": ["id_commande", "date", "client", "categorie",
                                    "quantite", "prix_unitaire_ht", "montant_ht"]}
LUNDI = date(2026, 11, 16)


def test_derniere_semaine_complete():
    assert derniere_semaine_complete(date(2026, 11, 27)) == LUNDI   # un vendredi
    assert derniere_semaine_complete(date(2026, 11, 23)) == LUNDI   # le lundi suivant


def test_meme_graine_memes_donnees():
    assert generer(REGIONS, LUNDI).equals(generer(REGIONS, LUNDI))


def test_les_neuf_pieges_sont_tous_trouves():
    ventes = generer(REGIONS, LUNDI).astype({"code_postal": "string", "id_commande": "string"})
    _, anomalies = controler(ventes, CONFIG)
    assert anomalies["type"].value_counts().to_dict() == {
        "Code postal vide": 3, "Doublon": 2, "Champ vide": 1, "Région vide": 1,
        "Valeur impossible": 1, "Montant incohérent": 1}
