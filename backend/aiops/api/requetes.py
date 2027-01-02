"""Requêtes partagées entre plusieurs routes."""

from sqlalchemy import Select, or_, select
from sqlalchemy.dialects.postgresql import distinct_on

from aiops.bdd import Prediction, Ticket
from aiops.bdd.enumerations import ClasseRisque, Statut

STATUTS_FERMES = (Statut.RESOLU, Statut.FERME, Statut.ANNULE)
STATUTS_OUVERTS = (Statut.NOUVEAU, Statut.EN_COURS, Statut.EN_ATTENTE)


def predictions_a_risque() -> Select:
    """Dernière prédiction de chaque ticket, classe ELEVE, ticket ouvert (inconnu de `tickets` ou non fermé)."""
    derniere = (
        select(Prediction.id)
        .where(Prediction.numero_ticket.is_not(None))
        .ext(distinct_on(Prediction.numero_ticket))
        .order_by(Prediction.numero_ticket, Prediction.calculee_le.desc(), Prediction.id.desc())
    ).subquery()
    return (
        select(Prediction)
        .join(derniere, derniere.c.id == Prediction.id)
        .outerjoin(Ticket, Ticket.numero == Prediction.numero_ticket)
        .where(Prediction.classe_risque == ClasseRisque.ELEVE)
        .where(or_(Ticket.id.is_(None), Ticket.statut.not_in(STATUTS_FERMES)))
    )
