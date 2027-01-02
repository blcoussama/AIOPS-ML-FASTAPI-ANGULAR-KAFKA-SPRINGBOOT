from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from aiops.api.dependances import session_base
from aiops.api.requetes import predictions_a_risque
from aiops.api.schemas import DemandePrediction, Page, Prediction, PredictionEnregistree
from aiops.api.securite import TOUS, UtilisateurConnecte, exiger
from aiops.bdd import Prediction as LignePrediction
from aiops.bdd.enumerations import OriginePrediction, Priorite
from aiops.modele.en_service import calculer_risque

routeur = APIRouter(tags=["Prédictions"])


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
def predire(
    demande: DemandePrediction,
    session: Session = Depends(session_base),
    utilisateur: UtilisateurConnecte = Depends(exiger(*TOUS)),
) -> Prediction:
    resultat = calculer_risque(
        session, demande.model_dump(exclude_none=False), OriginePrediction.DEMANDE, demandee_par=utilisateur.id
    )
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
    _: UtilisateurConnecte = Depends(exiger(*TOUS)),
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
    _: UtilisateurConnecte = Depends(exiger(*TOUS)),
) -> Page[PredictionEnregistree]:
    requete = predictions_a_risque()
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
