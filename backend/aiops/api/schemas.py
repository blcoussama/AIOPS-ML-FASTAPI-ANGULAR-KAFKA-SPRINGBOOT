"""Schémas Pydantic des entrées et sorties de l'API, identiques au contrat (docs/contrats/openapi.yaml)."""

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from aiops.bdd.enumerations import Algorithme, ClasseRisque, OriginePrediction, Priorite, Role, Statut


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


class TicketSortie(BaseModel):
    numero: str
    ouvert_le: datetime
    resolu_le: datetime | None = None
    priorite: Priorite
    statut: Statut
    categorie: str
    sous_categorie: str | None = None
    groupe: str | None = None
    canal: str | None = None
    delai_promis_minutes: int | None = None
    duree_resolution_minutes: float | None = None
    sla_depasse: bool | None = Field(default=None, description="Résultat réel, jamais une prédiction")


class FiltresRappel(BaseModel):
    debut: date | None = None
    fin: date | None = None
    priorite: list[str] = []
    categorie: list[str] = []
    statut: list[str] = []


class DelaiResolution(BaseModel):
    mediane: float | None
    moyenne: float | None


class VolumeJour(BaseModel):
    date: date
    volume: int


class Indicateurs(BaseModel):
    filtres: FiltresRappel
    volume: int = Field(description="Tickets dans les filtres, annulés exclus")
    backlog: int = Field(description="Tickets non résolus : NOUVEAU, EN_COURS, EN_ATTENTE")
    delai_resolution_heures: DelaiResolution
    taux_respect_sla: float | None = Field(description="En pourcentage")
    taux_depassement: float | None = Field(description="En pourcentage")
    tickets_dans_delai: int = Field(description="Tickets résolus dans le délai")
    tickets_hors_delai: int = Field(description="Tickets résolus hors délai")
    tickets_a_risque: int
    repartitions: dict[str, dict[str, int]]
    evolution: list[VolumeJour]


class ModeleSortie(BaseModel):
    version: str
    algorithme: Algorithme
    entraine_le: datetime
    version_jeu: str
    variables: list[str]
    parametres: dict[str, Any]
    metriques: dict[str, Any] = Field(description="Mesurées sur le jeu de test, pour la classe « SLA dépassé »")
    en_service: bool


class ParametreSortie(BaseModel):
    cle: str
    valeur: str
    modifie_par: str | None = None
    modifie_le: datetime | None = None


class NouvelleValeur(BaseModel):
    model_config = ConfigDict(extra="forbid")

    valeur: str = Field(examples=["0.6"])


class RapportImport(BaseModel):
    id: int
    fichier: str
    importe_le: datetime
    importe_par: str | None = None
    version_jeu: str | None = None
    lignes_lues: int
    lignes_acceptees: int
    lignes_rejetees: int
    doublons: int


class LigneRejetee(BaseModel):
    numero_ligne: int
    contenu: dict[str, Any]
    motif_rejet: str


class RapportQualite(BaseModel):
    import_id: int
    lignes: int
    completude: dict[str, float]
    doublons: int
    valeurs_distinctes: dict[str, int]
    repartitions: dict[str, dict[str, int]]
    cible: dict[str, Any] | None = None
    durees_aberrantes: int | None = None
    jeu_simule: bool | None = None


class Identifiants(BaseModel):
    model_config = ConfigDict(extra="forbid")

    identifiant: str = Field(min_length=1)
    mot_de_passe: str = Field(min_length=1)


class Jeton(BaseModel):
    jeton: str
    type: Literal["Bearer"] = "Bearer"
    expire_le: datetime
    identifiant: str
    role: Role
