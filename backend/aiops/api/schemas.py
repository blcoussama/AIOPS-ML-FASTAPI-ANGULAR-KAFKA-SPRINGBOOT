"""Schémas Pydantic des entrées et sorties de l'API, identiques au contrat (docs/contrats/openapi.yaml)."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from aiops.bdd.enumerations import ClasseRisque, OriginePrediction, Priorite


class Sante(BaseModel):
    statut: Literal["OK", "DEGRADE"]
    api: Literal["OK"] = "OK"
    base: Literal["OK", "INDISPONIBLE"]
    modele_en_service: str | None


class DemandePrediction(BaseModel):
    """Uniquement les informations connues à l'ouverture (règle 5.3) : tout autre champ est refusé."""

    model_config = ConfigDict(extra="forbid")

    numero: str | None = Field(default=None, examples=["INC-10025"])
    priorite: Priorite
    categorie: str = Field(min_length=1, examples=["Category 26"])
    sous_categorie: str | None = None
    groupe: str | None = Field(default=None, examples=["Group 70"])
    canal: str | None = Field(default=None, examples=["telephone"])
    ouvert_le: datetime


class FacteurRisque(BaseModel):
    variable: str
    valeur: str | None = None
    contribution: float


class Prediction(BaseModel):
    numero: str | None = None
    probabilite: float = Field(ge=0, le=1)
    classe_risque: ClasseRisque
    version_modele: str
    calculee_le: datetime
    facteurs: list[FacteurRisque] = []
    avertissement: Literal["Aide à la décision, pas une garantie."]


class PredictionEnregistree(BaseModel):
    id: int
    numero: str | None = None
    probabilite: float
    classe_risque: ClasseRisque
    version_modele: str
    calculee_le: datetime
    origine: OriginePrediction
    entrees: dict[str, Any]


class Page[T](BaseModel):
    elements: list[T]
    page: int
    taille: int
    total: int


class Erreur(BaseModel):
    status: int
    code: str
    message: str
    horodatage: datetime
    details: dict[str, Any] | None = None
