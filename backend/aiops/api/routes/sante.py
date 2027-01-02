from fastapi import APIRouter, Depends
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from aiops.api.dependances import session_base
from aiops.api.schemas import Sante
from aiops.bdd import Modele

routeur = APIRouter(tags=["Santé"])


@routeur.get("/api/sante", response_model=Sante, summary="État de l'API, de la base et du modèle en service")
def lire_sante(session: Session = Depends(session_base)) -> Sante:
    try:
        session.execute(text("SELECT 1"))
        version = session.scalar(select(Modele.version).where(Modele.en_service.is_(True)))
    except Exception:
        return Sante(statut="DEGRADE", base="INDISPONIBLE", modele_en_service=None)
    return Sante(statut="OK" if version else "DEGRADE", base="OK", modele_en_service=version)
