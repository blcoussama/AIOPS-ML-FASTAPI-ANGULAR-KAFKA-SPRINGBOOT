"""Nettoyage des valeurs d'un ticket (règles 5.1-5 à 5.1-7), appliqué à la reconstitution.
Règles écrites, reprises dans donnees/README.md ; la valeur d'origine reste dans `tickets.valeurs_origine`."""

import re
from decimal import Decimal

from aiops.donnees.correspondances import INCONNU

# Canal d'arrivée : valeurs de la source → valeurs de la plateforme (5.1-5)
CANAUX = {
    "Phone": "telephone",
    "Email": "email",
    "Self service": "libre_service",
    "IVR": "serveur_vocal",
    "Direct opening": "ouverture_directe",
}

# Catégorie manquante : valeur explicite, la colonne est obligatoire (5.1-6)
CATEGORIE_INCONNUE = "inconnue"

# Durée de résolution aberrante : plus de 90 jours (5.1-7). Elle est signalée, gardée telle quelle,
# et exclue des indicateurs de délai ; la cible du ticket reste valable (fournie par l'outil).
SEUIL_DUREE_ABERRANTE_MINUTES = 90 * 24 * 60

# Règle appliquée à chaque valeur manquante (5.1-6) : aucune valeur n'est inventée
REGLES_VALEURS_MANQUANTES = {
    "categorie": f"remplacée par « {CATEGORIE_INCONNUE} » (colonne obligatoire)",
    "sous_categorie": "laissée vide",
    "groupe": "laissée vide",
    "canal": "laissée vide",
    "resolu_le": "laissée vide : ticket exclu des indicateurs de délai",
    "sla_depasse": "laissée vide : ticket exclu de l'apprentissage et des taux de respect du SLA",
}


def libelle(texte: str | None) -> str | None:
    """Libellé sans espaces superflus ; None si absent ou inconnu dans la source."""
    texte = re.sub(r"\s+", " ", (texte or "").strip())
    return None if not texte or texte == INCONNU else texte


def canal(texte: str | None) -> str | None:
    valeur = libelle(texte)
    if valeur is None:
        return None
    return CANAUX.get(valeur, re.sub(r"[^a-z0-9]+", "_", valeur.lower()).strip("_"))


def categorie(texte: str | None) -> str:
    return libelle(texte) or CATEGORIE_INCONNUE


def duree_aberrante(duree_minutes: Decimal | float | None) -> bool:
    return duree_minutes is not None and float(duree_minutes) > SEUIL_DUREE_ABERRANTE_MINUTES
