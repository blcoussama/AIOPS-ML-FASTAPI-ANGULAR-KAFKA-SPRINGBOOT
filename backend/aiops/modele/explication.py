"""Explication des facteurs de risque (ML-07).

- Importance globale : baisse de la PR-AUC sur le jeu de test quand on mélange les valeurs d'une variable
  (importance par permutation, graine fixée). Elle est calculée à l'entraînement et enregistrée avec le modèle.
- Facteurs d'une prédiction : pour chaque variable, écart entre la probabilité du ticket et sa probabilité quand
  cette variable est remplacée par « manquant ». Positif : la variable augmente le risque de ce ticket.
"""

from typing import Any

import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.pipeline import Pipeline

from aiops.modele.variables import VARIABLE_DATE, VARIABLES_AUTORISEES

GRAINE = 42
JOURS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
REPETITIONS = 5


def importance_globale(pipeline: Pipeline, x_test: pd.DataFrame, y_test: pd.Series) -> dict[str, float]:
    resultat = permutation_importance(
        pipeline, x_test, y_test, scoring="average_precision", n_repeats=REPETITIONS, random_state=GRAINE
    )
    importances = {nom: round(float(v), 4) for nom, v in zip(x_test.columns, resultat.importances_mean, strict=True)}
    return dict(sorted(importances.items(), key=lambda element: element[1], reverse=True))


def _probabilite(pipeline: Pipeline, tickets: pd.DataFrame) -> pd.Series:
    return pd.Series(pipeline.predict_proba(tickets)[:, list(pipeline.classes_).index(True)], index=tickets.index)


def facteurs(pipeline: Pipeline, ticket: pd.DataFrame, nombre: int = 3) -> list[dict[str, Any]]:
    """Les `nombre` variables qui pèsent le plus sur la probabilité d'UN ticket (format `FacteurRisque`)."""
    ticket = ticket[list(VARIABLES_AUTORISEES)].head(1)
    variantes = [ticket]
    for nom in VARIABLES_AUTORISEES:
        sans = ticket.copy()
        # Date : remplacée par une heure et un jour neutres (lundi 00 h), les catégories par « manquant »
        sans[nom] = pd.Timestamp("2016-01-04", tz="UTC") if nom == VARIABLE_DATE else None
        variantes.append(sans)
    probabilites = _probabilite(pipeline, pd.concat(variantes, ignore_index=True))
    reference = probabilites.iloc[0]
    resultats = []
    for position, nom in enumerate(VARIABLES_AUTORISEES, start=1):
        valeur = ticket.iloc[0][nom]
        if nom == VARIABLE_DATE:
            date = pd.Timestamp(valeur)
            valeur = f"{JOURS[date.day_of_week]} {date.hour} h"
        resultats.append(
            {
                "variable": nom,
                "valeur": None if pd.isna(valeur) else str(valeur),
                "contribution": round(float(reference - probabilites.iloc[position]), 4),
            }
        )
    resultats.sort(key=lambda facteur: abs(facteur["contribution"]), reverse=True)
    return resultats[:nombre]
