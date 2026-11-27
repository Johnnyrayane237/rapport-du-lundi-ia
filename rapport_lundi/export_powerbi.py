"""Étape 5 : les fichiers que Power BI relit chaque semaine.

Power BI ne recalcule pas les contrôles : il lit des données déjà propres.
Les fichiers sont écrasés à chaque exécution ; dans Power BI, « Actualiser » suffit.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd


def exporter(propres: pd.DataFrame, anomalies: pd.DataFrame, ind: dict, dossier: Path) -> list[Path]:
    dossier.mkdir(parents=True, exist_ok=True)
    ventes = propres.copy()
    ventes["date"] = ventes["date"].dt.date
    ventes["semaine"] = propres["date"].dt.isocalendar().week.astype(int)
    fichiers = {
        "ventes_propres.csv": ventes,
        "anomalies.csv": anomalies.assign(semaine=int(ind["numero_semaine"])),
        "regions_semaine.csv": pd.DataFrame(ind["regions"]).assign(semaine=int(ind["numero_semaine"])),
        "historique.csv": pd.DataFrame(ind["historique"]),
    }
    chemins = []
    for nom, df in fichiers.items():
        chemin = dossier / nom
        df.to_csv(chemin, index=False, encoding="utf-8-sig")  # utf-8-sig : les accents s'affichent bien dans Excel et Power BI
        chemins.append(chemin)
    return chemins
