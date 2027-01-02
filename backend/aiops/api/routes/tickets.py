from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from aiops.api.dependances import session_base
from aiops.api.filtres import Filtres, filtres
from aiops.api.schemas import Page, TicketSortie
from aiops.api.securite import TOUS, UtilisateurConnecte, exiger
from aiops.bdd import Ticket

routeur = APIRouter(tags=["Tickets et indicateurs"])


@routeur.get("/api/tickets", response_model=Page[TicketSortie], summary="Tickets filtrés et paginés")
def lister_tickets(
    choix: Filtres = Depends(filtres),
    page: int = Query(1, ge=1),
    taille: int = Query(20, ge=1, le=100),
    session: Session = Depends(session_base),
    _: UtilisateurConnecte = Depends(exiger(*TOUS)),
) -> Page[TicketSortie]:
    requete = choix.appliquer(select(Ticket))
    total = session.scalar(select(func.count()).select_from(requete.subquery())) or 0
    lignes = session.scalars(
        requete.order_by(Ticket.ouvert_le.desc(), Ticket.numero).offset((page - 1) * taille).limit(taille)
    )
    elements = [
        TicketSortie.model_validate(
            {
                colonne: getattr(t, colonne)
                for colonne in TicketSortie.model_fields
                if colonne != "duree_resolution_minutes"
            }
            | {"duree_resolution_minutes": float(t.duree_resolution_minutes) if t.duree_resolution_minutes else None}
        )
        for t in lignes
    ]
    return Page(elements=elements, page=page, taille=taille, total=total)
