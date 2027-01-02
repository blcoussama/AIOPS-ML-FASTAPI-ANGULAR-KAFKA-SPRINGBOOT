from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from aiops.api.dependances import session_base
from aiops.api.schemas import DemandePrediction, Page, Prediction, PredictionEnregistree
from aiops.bdd import Prediction as LignePrediction
from aiops.bdd import Ticket
from aiops.bdd.enumerations import ClasseRisque, OriginePrediction, Priorite, Statut
from aiops.modele.en_service import calculer_risque

routeur = APIRouter(tags=["Prédictions"])

STATUTS_FERMES = (Statut.RESOLU, Statut.FERME, Statut.ANNULE)


def enregistree(ligne: LignePrediction) -> PredictionEnregistree:
    return PredictionEnregistree(
        id=ligne.id,
        numero=ligne.numero_ticket,
        probabilite=float(ligne.probabilite),
        classe_risque=ligne.classe_risque,
        version_modele=ligne.version_modele,
        calculee_le=ligne.calculee_le,
        origine=ligne.origine,
        entrees=ligne.entrees,
    )


@routeur.post("/api/predictions", response_model=Prediction, summary="Prédire le risque d'un ticket à son ouverture")
def predire(demande: DemandePrediction, session: Session = Depends(session_base)) -> Prediction:
    resultat = calculer_risque(session, demande.model_dump(exclude_none=False), OriginePrediction.DEMANDE)
    return Prediction(**{cle: valeur for cle, valeur in resultat.items() if cle != "id"})


@routeur.get(
    "/api/predictions",
    response_model=list[PredictionEnregistree],
    summary="Dernières prédictions, de la plus récente à la plus ancienne",
)
def lister_predictions(
    origine: OriginePrediction | None = None,
    limite: int = Query(50, ge=1, le=200),
    session: Session = Depends(session_base),
) -> list[PredictionEnregistree]:
    requete = select(LignePrediction).order_by(LignePrediction.calculee_le.desc(), LignePrediction.id.desc())
    if origine is not None:
        requete = requete.where(LignePrediction.origine == origine)
    return [enregistree(ligne) for ligne in session.scalars(requete.limit(limite))]


@routeur.get(
    "/api/predictions/a-risque",
    response_model=Page[PredictionEnregistree],
    summary="Tickets ouverts à risque élevé, du plus au moins menacé",
)
def lister_tickets_a_risque(
    priorite: list[Priorite] | None = Query(None),
    categorie: list[str] | None = Query(None),
    page: int = Query(1, ge=1),
    taille: int = Query(20, ge=1, le=100),
    session: Session = Depends(session_base),
) -> Page[PredictionEnregistree]:
    # Dernière prédiction de chaque ticket
    derniere = (
        select(LignePrediction.id)
        .where(LignePrediction.numero_ticket.is_not(None))
        .distinct(LignePrediction.numero_ticket)
        .order_by(LignePrediction.numero_ticket, LignePrediction.calculee_le.desc(), LignePrediction.id.desc())
    ).subquery()
    requete = (
        select(LignePrediction)
        .join(derniere, derniere.c.id == LignePrediction.id)
        .outerjoin(Ticket, Ticket.numero == LignePrediction.numero_ticket)
        .where(LignePrediction.classe_risque == ClasseRisque.ELEVE)
        # Ouvert : inconnu de la table des tickets (reçu en temps réel) ou pas encore résolu
        .where(or_(Ticket.id.is_(None), Ticket.statut.not_in(STATUTS_FERMES)))
    )
    if priorite:
        requete = requete.where(LignePrediction.entrees["priorite"].astext.in_([p.value for p in priorite]))
    if categorie:
        requete = requete.where(LignePrediction.entrees["categorie"].astext.in_(categorie))
    total = session.scalar(select(func.count()).select_from(requete.subquery())) or 0
    lignes = session.scalars(
        requete.order_by(LignePrediction.probabilite.desc(), LignePrediction.id)
        .offset((page - 1) * taille)
        .limit(taille)
    )
    return Page(elements=[enregistree(ligne) for ligne in lignes], page=page, taille=taille, total=total)
