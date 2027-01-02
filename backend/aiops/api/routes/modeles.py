from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from aiops.api.dependances import session_base
from aiops.api.schemas import ModeleSortie
from aiops.api.securite import TOUS, UtilisateurConnecte, exiger
from aiops.bdd import Modele
from aiops.bdd.enumerations import Role
from aiops.modele.versions import mettre_en_service, modele_en_service

routeur = APIRouter(tags=["Modèles"])


def sortie(modele: Modele) -> ModeleSortie:
    return ModeleSortie.model_validate(modele, from_attributes=True)


@routeur.get(
    "/api/modeles",
    response_model=list[ModeleSortie],
    summary="Versions entraînées, de la plus récente à la plus ancienne",
)
def lister_modeles(
    session: Session = Depends(session_base), _: UtilisateurConnecte = Depends(exiger(*TOUS))
) -> list[ModeleSortie]:
    modeles = session.scalars(select(Modele).order_by(Modele.entraine_le.desc(), Modele.version))
    return [sortie(m) for m in modeles]


@routeur.get(
    "/api/modeles/en-service",
    response_model=ModeleSortie,
    summary="Modèle en service, avec ses variables et ses métriques",
)
def lire_modele_en_service(
    session: Session = Depends(session_base), _: UtilisateurConnecte = Depends(exiger(*TOUS))
) -> ModeleSortie:
    return sortie(modele_en_service(session))


@routeur.patch(
    "/api/modeles/{version}/mise-en-service",
    response_model=ModeleSortie,
    summary="Mettre une version du modèle en service (une seule à la fois, ses seuils sont installés)",
)
def changer_modele_en_service(
    version: str,
    session: Session = Depends(session_base),
    _: UtilisateurConnecte = Depends(exiger(Role.DATA_SCIENTIST)),
) -> ModeleSortie:
    return sortie(mettre_en_service(session, version))
