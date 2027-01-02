"""Énumérations du domaine, identiques au contrat de la base et au contrat de l'API."""

from enum import StrEnum


class Priorite(StrEnum):
    CRITIQUE = "CRITIQUE"
    HAUTE = "HAUTE"
    MOYENNE = "MOYENNE"
    BASSE = "BASSE"


class Statut(StrEnum):
    NOUVEAU = "NOUVEAU"
    EN_COURS = "EN_COURS"
    EN_ATTENTE = "EN_ATTENTE"
    RESOLU = "RESOLU"
    FERME = "FERME"
    ANNULE = "ANNULE"


class ClasseRisque(StrEnum):
    FAIBLE = "FAIBLE"
    MOYEN = "MOYEN"
    ELEVE = "ELEVE"


class OriginePrediction(StrEnum):
    DEMANDE = "DEMANDE"
    TEMPS_REEL = "TEMPS_REEL"


class Role(StrEnum):
    AGENT = "AGENT"
    RESPONSABLE = "RESPONSABLE"
    DATA_SCIENTIST = "DATA_SCIENTIST"
    ADMIN = "ADMIN"


class Algorithme(StrEnum):
    BASELINE = "BASELINE"
    REGRESSION_LOGISTIQUE = "REGRESSION_LOGISTIQUE"
    RANDOM_FOREST = "RANDOM_FOREST"
