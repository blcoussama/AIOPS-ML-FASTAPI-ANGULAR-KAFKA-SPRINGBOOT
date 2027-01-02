"""Filtres communs aux tickets et aux indicateurs : période d'ouverture, priorités, catégories, statuts."""

from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta

from fastapi import Query
from sqlalchemy import Select

from aiops.bdd import Ticket
from aiops.bdd.enumerations import Priorite, Statut


@dataclass
class Filtres:
    debut: date | None = None
    fin: date | None = None
    priorite: list[Priorite] = field(default_factory=list)
    categorie: list[str] = field(default_factory=list)
    statut: list[Statut] = field(default_factory=list)

    def appliquer(self, requete: Select) -> Select:
        if self.debut:
            requete = requete.where(Ticket.ouvert_le >= datetime.combine(self.debut, time.min, UTC))
        if self.fin:
            requete = requete.where(Ticket.ouvert_le < datetime.combine(self.fin + timedelta(days=1), time.min, UTC))
        if self.priorite:
            requete = requete.where(Ticket.priorite.in_(self.priorite))
        if self.categorie:
            requete = requete.where(Ticket.categorie.in_(self.categorie))
        if self.statut:
            requete = requete.where(Ticket.statut.in_(self.statut))
        return requete

    def rappel(self) -> dict:
        return {
            "debut": self.debut,
            "fin": self.fin,
            "priorite": [p.value for p in self.priorite],
            "categorie": self.categorie,
            "statut": [s.value for s in self.statut],
        }


def filtres(
    debut: date | None = Query(None, description="Début de la période (date d'ouverture, incluse)"),
    fin: date | None = Query(None, description="Fin de la période (date d'ouverture, incluse)"),
    priorite: list[Priorite] = Query([]),
    categorie: list[str] = Query([]),
    statut: list[Statut] = Query([]),
) -> Filtres:
    return Filtres(debut, fin, priorite, categorie, statut)
