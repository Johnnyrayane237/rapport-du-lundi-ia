"""Le rapport affiche-t-il l'erreur évitée et la vérification du commentaire ?"""

from datetime import date

from rapport_lundi import commentaire, controles, indicateurs, rapport_html
from rapport_lundi.generer_donnees import generer
from tests.test_generateur import CONFIG, REGIONS

CONFIG_RAPPORT = {**CONFIG, "entreprise": "Maison Lumen", "mention_demo": "Données fictives.",
                  "seuils": {**CONFIG["seuils"], "variation_notable_pct": 10},
                  "ia": {"modele": "x", "effort": "low", "nb_lignes": 5, "essais_max": 2}}


def produire():
    lundi = date(2026, 11, 16)
    ventes = generer(REGIONS, lundi).astype({"code_postal": "string", "id_commande": "string"})
    propres, anomalies = controles.controler(ventes, CONFIG_RAPPORT)
    ind = indicateurs.calculer(propres, lundi)
    ind["impact"] = indicateurs.impact_controles(ind, anomalies)
    faits = commentaire.faits(ind, anomalies)
    com = commentaire.rediger(faits, CONFIG_RAPPORT, utiliser_ia=False)
    return rapport_html.generer(ind, anomalies, com, CONFIG_RAPPORT, faits), faits


def test_le_rapport_montre_l_erreur_evitee():
    html, faits = produire()
    assert "L'erreur évitée cette semaine" in html
    assert faits["chiffre_affaires_sans_controle"] in html


def test_aucun_nombre_du_commentaire_n_est_marque_invente():
    html, _ = produire()
    assert 'class="nb ok"' in html and 'class="nb ko"' not in html
    assert " 0 inventé." in html
