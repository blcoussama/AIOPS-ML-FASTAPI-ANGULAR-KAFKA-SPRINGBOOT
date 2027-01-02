"""Correspondance entre les valeurs de la source et les énumérations de la plateforme (règle 5.1-5).
La valeur d'origine est toujours gardée dans `tickets.valeurs_origine`."""

from aiops.bdd.enumerations import Priorite, Statut

PRIORITES: dict[str, Priorite] = {
    "1 - Critical": Priorite.CRITIQUE,
    "2 - High": Priorite.HAUTE,
    "3 - Moderate": Priorite.MOYENNE,
    "4 - Low": Priorite.BASSE,
}

STATUTS: dict[str, Statut] = {
    "New": Statut.NOUVEAU,
    "Active": Statut.EN_COURS,
    "Awaiting User Info": Statut.EN_ATTENTE,
    "Awaiting Problem": Statut.EN_ATTENTE,
    "Awaiting Vendor": Statut.EN_ATTENTE,
    "Awaiting Evidence": Statut.EN_ATTENTE,
    "Resolved": Statut.RESOLU,
    "Closed": Statut.FERME,
    "Canceled": Statut.ANNULE,
}

# Valeur manquante dans la source (donnees/README.md)
INCONNU = "?"
