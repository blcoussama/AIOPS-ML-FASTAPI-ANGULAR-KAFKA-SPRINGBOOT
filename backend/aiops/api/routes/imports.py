from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from aiops.api.dependances import session_base
from aiops.api.schemas import LigneRejetee, Page, RapportImport, RapportQualite
from aiops.api.securite import UtilisateurConnecte, exiger
from aiops.bdd import Import, TicketBrut, Utilisateur
from aiops.bdd.enumerations import Role
from aiops.commun.erreurs import ErreurMetier
from aiops.donnees.importer import importer_fichier
from aiops.donnees.qualite import rapport_qualite

routeur = APIRouter(tags=["Imports et qualité"])


def rapport(session: Session, ligne: Import) -> RapportImport:
    auteur = session.get(Utilisateur, ligne.importe_par) if ligne.importe_par else None
    return RapportImport(
        id=ligne.id,
        fichier=ligne.fichier,
        importe_le=ligne.importe_le,
        importe_par=auteur.identifiant if auteur else None,
        version_jeu=ligne.version_jeu,
        lignes_lues=ligne.lignes_lues,
        lignes_acceptees=ligne.lignes_acceptees,
        lignes_rejetees=ligne.lignes_rejetees,
        doublons=ligne.doublons,
    )


@routeur.post(
    "/api/imports",
    response_model=RapportImport,
    status_code=201,
    summary="Importer un fichier de tickets (CSV ou JSON, 50 Mo au plus)",
)
async def importer(
    fichier: UploadFile = File(..., description="Fichier .csv ou .json"),
    version_jeu: str | None = Form(None),
    session: Session = Depends(session_base),
    utilisateur: UtilisateurConnecte = Depends(exiger(Role.DATA_SCIENTIST, Role.ADMIN)),
) -> RapportImport:
    contenu = await fichier.read()
    ligne = importer_fichier(
        session, contenu, fichier.filename or "fichier", version_jeu=version_jeu, importe_par=utilisateur.id
    )
    session.refresh(ligne)
    return rapport(session, ligne)


@routeur.get("/api/imports", response_model=Page[RapportImport], summary="Imports, du plus récent au plus ancien")
def lister_imports(
    page: int = Query(1, ge=1),
    taille: int = Query(20, ge=1, le=100),
    session: Session = Depends(session_base),
    _: UtilisateurConnecte = Depends(exiger(Role.DATA_SCIENTIST, Role.ADMIN)),
) -> Page[RapportImport]:
    total = session.scalar(select(func.count()).select_from(Import)) or 0
    lignes = session.scalars(
        select(Import).order_by(Import.importe_le.desc(), Import.id.desc()).offset((page - 1) * taille).limit(taille)
    )
    return Page(elements=[rapport(session, i) for i in lignes], page=page, taille=taille, total=total)


@routeur.get("/api/imports/{id}/rejets", response_model=Page[LigneRejetee], summary="Lignes rejetées d'un import")
def lister_rejets(
    id: int,
    page: int = Query(1, ge=1),
    taille: int = Query(20, ge=1, le=100),
    session: Session = Depends(session_base),
    _: UtilisateurConnecte = Depends(exiger(Role.DATA_SCIENTIST, Role.ADMIN)),
) -> Page[LigneRejetee]:
    if session.get(Import, id) is None:
        raise ErreurMetier(404, "IMPORT_INTROUVABLE", f"L'import n° {id} n'existe pas.")
    rejets = select(TicketBrut).where(TicketBrut.import_id == id, TicketBrut.motif_rejet.is_not(None))
    total = session.scalar(select(func.count()).select_from(rejets.subquery())) or 0
    lignes = session.scalars(rejets.order_by(TicketBrut.numero_ligne).offset((page - 1) * taille).limit(taille))
    elements = [LigneRejetee(numero_ligne=r.numero_ligne, contenu=r.contenu, motif_rejet=r.motif_rejet) for r in lignes]
    return Page(elements=elements, page=page, taille=taille, total=total)


@routeur.get("/api/qualite", response_model=RapportQualite, summary="Rapport de qualité des données du dernier import")
def lire_qualite(
    session: Session = Depends(session_base), _: UtilisateurConnecte = Depends(exiger(Role.DATA_SCIENTIST, Role.ADMIN))
) -> RapportQualite:
    return RapportQualite(**rapport_qualite(session))
