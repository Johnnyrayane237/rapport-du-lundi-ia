"""Étape 2 : calculer les chiffres clés, sur les seules données propres.

Tous les chiffres du rapport viennent d'ici, calculés par du code testé.
L'IA ne calcule rien : elle reçoit ces chiffres et les commente.
"""

from __future__ import annotations

from datetime import date, timedelta

import pandas as pd


def variation_pct(nouveau: float, ancien: float) -> float | None:
    """Variation en pourcentage, arrondie à 0,1 point. None si l'ancienne valeur est nulle."""
    if not ancien:
        return None
    return round((nouveau - ancien) / ancien * 100, 1)


def calculer(propres: pd.DataFrame, lundi: date) -> dict:
    """Chiffres de la semaine qui commence le lundi `lundi`, comparés à la semaine précédente."""
    df = propres.copy()
    # Le lundi de la semaine de chaque vente (day_of_week : lundi = 0, dimanche = 6).
    df["lundi"] = (df["date"] - pd.to_timedelta(df["date"].dt.day_of_week, unit="D")).dt.date

    semaine = df[df["lundi"] == lundi]
    precedente = df[df["lundi"] == lundi - timedelta(weeks=1)]

    def resume(d: pd.DataFrame) -> dict:
        ca, nb = float(d["montant_ht"].sum()), int(d["id_commande"].nunique())
        return {"ca": round(ca, 2), "commandes": nb, "panier": round(ca / nb, 2) if nb else 0.0}

    s, p = resume(semaine), resume(precedente)

    # Par région : chiffre d'affaires de la semaine, de la précédente, et la variation.
    regions = []
    for region in sorted(df["region"].unique()):
        ca_s = float(semaine.loc[semaine["region"] == region, "montant_ht"].sum())
        ca_p = float(precedente.loc[precedente["region"] == region, "montant_ht"].sum())
        regions.append({"region": region, "ca": round(ca_s, 2), "ca_precedent": round(ca_p, 2),
                        "variation": variation_pct(ca_s, ca_p)})
    regions.sort(key=lambda r: r["ca"], reverse=True)

    categories = (semaine.groupby("categorie")["montant_ht"].sum().sort_values(ascending=False).round(2))

    # L'historique : une valeur par semaine, pour la courbe.
    historique = (df[df["lundi"] <= lundi].groupby("lundi")["montant_ht"].sum().round(2))

    return {
        "lundi": lundi,
        "dimanche": lundi + timedelta(days=6),
        "numero_semaine": lundi.isocalendar().week,
        "semaine": s,
        "precedente": p,
        "variations": {k: variation_pct(s[k], p[k]) for k in ("ca", "commandes", "panier")},
        "regions": regions,
        "categories": [{"categorie": c, "ca": float(v)} for c, v in categories.items()],
        "historique": [{"lundi": l, "numero": l.isocalendar().week, "ca": float(v)} for l, v in historique.items()],
    }


def impact_controles(ind: dict, anomalies: pd.DataFrame) -> dict:
    """L'erreur évitée : ce que le rapport aurait affiché si on avait additionné le fichier brut.

    Fichier brut = lignes propres + lignes retirées ou exclues par les contrôles.
    On recompte donc les lignes écartées, semaine par semaine, à partir de leur montant d'origine.
    """
    ecartees = anomalies[anomalies["action"].str.startswith(("Retirée", "Exclue"))].copy()
    ecartees["jour"] = pd.to_datetime(ecartees["date_brute"], errors="coerce")
    lundi = pd.Timestamp(ind["lundi"])

    def dans_la_semaine(debut):
        return ecartees[(ecartees["jour"] >= debut) & (ecartees["jour"] < debut + pd.Timedelta(days=7))]

    s, p = dans_la_semaine(lundi), dans_la_semaine(lundi - pd.Timedelta(days=7))
    ca_brut = round(ind["semaine"]["ca"] + float(s["montant_brut"].sum()), 2)
    ca_brut_prec = round(ind["precedente"]["ca"] + float(p["montant_brut"].sum()), 2)
    causes = (s.groupby("type")["montant_brut"].agg(["sum", "count"]).reset_index()
              .rename(columns={"sum": "montant", "count": "lignes"}))
    causes = causes.reindex(causes["montant"].abs().sort_values(ascending=False).index)
    return {
        "ca_brut": ca_brut,
        "variation_brute": variation_pct(ca_brut, ca_brut_prec),
        "ecart": round(ca_brut - ind["semaine"]["ca"], 2),
        "ecart_pct": variation_pct(ca_brut, ind["semaine"]["ca"]),
        "causes": [{"type": c.type, "montant": round(float(c.montant), 2), "lignes": int(c.lignes)}
                   for c in causes.itertuples()],
    }
