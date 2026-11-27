"""Le cœur du projet : un commentaire qui contient un chiffre inventé doit être rejeté."""

import json
from types import SimpleNamespace

from rapport_lundi.commentaire import (commentaire_regles, euros, nombres, pct, rediger,
                                       verifier)

CONFIG = {"entreprise": "Maison Lumen",
          "ia": {"modele": "claude-opus-5-5", "effort": "low", "nb_lignes": 5, "essais_max": 2}}

FAITS = {
    "periode": "du 16 au 22 novembre 2026", "numero_semaine": 47,
    "chiffre_affaires_ht": euros(83957), "variation_chiffre_affaires": pct(-2.2),
    "commandes": 405, "variation_commandes": pct(-1.0),
    "panier_moyen_ht": euros(207.3), "variation_panier_moyen": pct(-1.2),
    "plus_forte_baisse": {"region": "Est", "variation": pct(-43.1), "chiffre_affaires_ht": euros(8498)},
    "plus_forte_hausse": {"region": "Île-de-France", "variation": pct(20.0), "chiffre_affaires_ht": euros(30000)},
    "regions": {"Est": pct(-43.1), "Île-de-France": pct(20.0)},
    "anomalies_total": 9, "anomalies_par_type": {"Doublon": 2}, "lignes_exclues_du_calcul": 5,
}


def test_mise_en_forme_francaise():
    assert euros(48250.5) == "48 250 €"
    assert pct(-6.2) == "−6,2 %" and pct(12) == "+12,0 %" and pct(0) == "0,0 %"
    assert pct(None) == "n.c."


def test_lecture_des_nombres_d_un_texte():
    assert nombres("48 251 € et −6,2 % sur 3 régions") == [48251.0, 6.2, 3.0]
    assert nombres("1 250 000 €") == [1250000.0]


def test_un_texte_fidele_est_accepte():
    texte = "Semaine 47 : 83 957 € HT, soit −2,2 %. L'Est recule de 43,1 %."
    assert verifier(texte, FAITS) == []


def test_un_chiffre_invente_est_detecte():
    texte = "Semaine 47 : 83 957 € HT, soit −2,5 %."    # −2,5 n'existe nulle part
    assert verifier(texte, FAITS) == [2.5]


def test_un_calcul_fait_par_l_ia_est_refuse():
    # L'IA ne doit rien calculer : l'écart 83 957 − 8 498 n'est pas dans les faits.
    assert verifier("Hors Est, il reste 75 459 €.", FAITS) == [75459.0]


def test_le_commentaire_des_regles_passe_toujours_la_verification():
    assert verifier(commentaire_regles(FAITS), FAITS) == []


class FausseIA:
    """Remplace Claude pendant les tests : pas de clé, pas de frais, réponses connues."""

    def __init__(self, *reponses):
        self.reponses, self.appels = list(reponses), 0
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))

    def create(self, **kwargs):
        self.appels += 1
        texte = self.reponses.pop(0)
        return SimpleNamespace(stop_reason="end_turn", content=[SimpleNamespace(type="text", text=texte)])


def test_le_texte_de_l_ia_est_garde_s_il_est_juste():
    ia = FausseIA("Le chiffre d'affaires atteint 83 957 € (−2,2 %).")
    com = rediger(FAITS, CONFIG, client=ia)
    assert com["source"] == "ia" and com["chiffres_verifies"] == 2


def test_l_ia_a_droit_a_un_second_essai():
    ia = FausseIA("Ventes : 84 000 €.", "Ventes : 83 957 €.")
    com = rediger(FAITS, CONFIG, client=ia)
    assert ia.appels == 2 and com["source"] == "ia"
    assert "rejeté" in com["journal"][0]


def test_apres_deux_refus_les_regles_prennent_le_relais():
    ia = FausseIA("Ventes : 84 000 €.", "Ventes : 90 000 €.")
    com = rediger(FAITS, CONFIG, client=ia)
    assert com["source"] == "regles"
    assert com["texte"] == commentaire_regles(FAITS)


def test_sans_ia_le_rapport_part_quand_meme():
    com = rediger(FAITS, CONFIG, utiliser_ia=False)
    assert com["source"] == "regles" and verifier(com["texte"], FAITS) == []


def test_les_faits_sont_du_json_valide():
    json.dumps(FAITS, ensure_ascii=False)


# ---------- La vérification visible dans le rapport ----------
from rapport_lundi.commentaire import annoter, sources  # noqa: E402


def test_chaque_nombre_du_commentaire_des_regles_a_une_origine():
    for morceau, origines in annoter(commentaire_regles(FAITS), FAITS):
        assert origines != [], f"« {morceau} » n'a pas d'origine"


def test_le_nombre_invente_est_marque_sans_origine():
    morceaux = annoter("Hausse de +6,4\u202f% sur 83\u202f957 €.", FAITS)
    assert ("+6,4\u202f%", []) in morceaux
    assert ("83\u202f957 €", ["Chiffre d'affaires HT : 83\u202f957 €"]) in morceaux


def test_l_origine_d_un_nombre_imbrique_est_lisible():
    assert "Plus forte baisse · variation : −43,1\u202f%" in sources(FAITS)[43.1]


def test_les_essais_rejetes_sont_gardes_pour_le_rapport():
    ia = FausseIA("Ventes : 84\u202f000 €.", "Ventes : 83\u202f957 €.")
    com = rediger(FAITS, CONFIG, client=ia)
    assert com["rejets"] == [{"essai": 1, "texte": "Ventes : 84\u202f000 €.", "inventes": [84000.0]}]
