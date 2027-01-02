"""Le calcul du risque, écrit UNE SEULE FOIS (conception 2.2) : appelé par l'API (prédiction à la demande)
et par le service de calcul en temps réel. Il ne reçoit que les informations connues à l'ouverture (5.3),
applique le modèle en service et ses seuils, rend les facteurs et enregistre la prédiction (5.5-3)."""

from datetime import UTC, datetime
from decimal import Decimal
from functools import lru_cache
from typing import Any

import pandas as pd
from sklearn.pipeline import Pipeline
from sqlalchemy.orm import Session

from aiops.bdd import Prediction
from aiops.bdd.enumerations import OriginePrediction
from aiops.commun.erreurs import ErreurMetier
from aiops.modele.explication import facteurs
from aiops.modele.seuils import classe_risque, lire_seuils
from aiops.modele.variables import VARIABLES_AUTORISEES, verifier_variables
from aiops.modele.versions import charger_pipeline, modele_en_service

AVERTISSEMENT = "Aide à la décision, pas une garantie."


@lru_cache(maxsize=4)
def _pipeline(version: str) -> Pipeline:
    return charger_pipeline(version)


def calculer_risque(
    session: Session,
    entrees: dict[str, Any],
    origine: OriginePrediction = OriginePrediction.DEMANDE,
    evenement_id: str | None = None,
    demandee_par: int | None = None,
) -> dict[str, Any]:
    """`entrees` : numero (facultatif) et les variables autorisées, avec `ouvert_le` en datetime.
    Rend la prédiction (format `Prediction` du contrat) et l'enregistre dans `predictions`."""
    champs = {cle for cle in entrees if cle != "numero"}
    verifier_variables(champs)
    modele = modele_en_service(session)
    seuils = lire_seuils(session)
    if seuils is None:
        raise ErreurMetier(503, "AUCUN_MODELE_EN_SERVICE", "Les seuils de risque du modèle en service sont absents.")
    pipeline = _pipeline(modele.version)
    ligne = {nom: entrees.get(nom) for nom in VARIABLES_AUTORISEES}
    ticket = pd.DataFrame([ligne])
    ticket["ouvert_le"] = pd.to_datetime(ticket["ouvert_le"], utc=True)
    probabilite = float(pipeline.predict_proba(ticket)[0, list(pipeline.classes_).index(True)])
    classe = classe_risque(probabilite, seuils["seuil_moyen"], seuils["seuil_eleve"])
    calculee_le = datetime.now(UTC)
    enregistrement = Prediction(
        numero_ticket=entrees.get("numero"),
        calculee_le=calculee_le,
        entrees={cle: (v.isoformat() if isinstance(v, datetime) else v) for cle, v in entrees.items()},
        probabilite=Decimal(str(round(probabilite, 4))),
        classe_risque=classe,
        version_modele=modele.version,
        origine=origine,
        evenement_id=evenement_id,
        demandee_par=demandee_par,
    )
    session.add(enregistrement)
    session.flush()
    return {
        "id": enregistrement.id,
        "numero": entrees.get("numero"),
        "probabilite": round(probabilite, 4),
        "classe_risque": classe,
        "version_modele": modele.version,
        "calculee_le": calculee_le,
        "facteurs": facteurs(pipeline, ticket),
        "avertissement": AVERTISSEMENT,
    }
