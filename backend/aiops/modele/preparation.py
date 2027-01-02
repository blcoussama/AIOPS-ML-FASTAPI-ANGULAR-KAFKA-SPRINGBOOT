"""Pipeline de préparation (règles 5.4-1 et 5.4-6) : il est ajusté sur les tickets d'apprentissage seulement,
puis sauvegardé avec le modèle. La prédiction lui passe le ticket brut, sans aucune préparation à côté.

- Catégories (priorité, catégorie, sous-catégorie, groupe, canal) : valeur manquante remplacée par « manquant »,
  puis encodage one-hot ; les valeurs rares (moins de 20 tickets) sont regroupées, une valeur jamais vue est ignorée.
- Date d'ouverture : heure et jour de la semaine, encodés comme des catégories.
"""

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder

from aiops.modele.variables import VARIABLE_DATE, VARIABLES_CATEGORIELLES

FREQUENCE_MINIMALE = 20


def remplacer_manquants(colonnes: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(colonnes).astype(object).where(pd.notna(colonnes), "manquant").astype(str)


def heure_et_jour(colonne: pd.DataFrame) -> np.ndarray:
    dates = pd.to_datetime(pd.DataFrame(colonne).iloc[:, 0], utc=True)
    return np.column_stack([dates.dt.hour.to_numpy(), dates.dt.day_of_week.to_numpy()])


def noms_heure_et_jour(_transformateur, _noms_entree) -> np.ndarray:
    return np.array(["heure", "jour_semaine"])


def creer_preparation() -> ColumnTransformer:
    categories = Pipeline(
        [
            ("manquants", FunctionTransformer(remplacer_manquants, feature_names_out="one-to-one")),
            ("encodage", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=FREQUENCE_MINIMALE)),
        ]
    )
    date = Pipeline(
        [
            ("heure_jour", FunctionTransformer(heure_et_jour, feature_names_out=noms_heure_et_jour)),
            ("encodage", OneHotEncoder(handle_unknown="ignore")),
        ]
    )
    return ColumnTransformer(
        [("categories", categories, list(VARIABLES_CATEGORIELLES)), ("date", date, [VARIABLE_DATE])],
        remainder="drop",
    )
