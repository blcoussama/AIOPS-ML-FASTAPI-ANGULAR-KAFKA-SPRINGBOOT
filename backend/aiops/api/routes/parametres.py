"""Paramètres modifiables : seuils des classes de risque et rythme du simulateur."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from aiops.api.dependances import session_base
from aiops.api.schemas import NouvelleValeur, ParametreSortie
from aiops.api.securite import UtilisateurConnecte, exiger
from aiops.bdd import Parametre, Utilisateur
from aiops.bdd.enumerations import Role
from aiops.commun.erreurs import ErreurMetier

routeur = APIRouter(tags=["Paramètres"])

CLES = ("seuil_moyen", "seuil_eleve", "rythme_simulateur_secondes")


def sortie(session: Session, parametre: Parametre) -> ParametreSortie:
    auteur = session.get(Utilisateur, parametre.modifie_par) if parametre.modifie_par else None
    return ParametreSortie(
        cle=parametre.cle,
        valeur=parametre.valeur,
        modifie_par=auteur.identifiant if auteur else None,
        modifie_le=parametre.modifie_le,
    )


def invalide(message: str) -> ErreurMetier:
    return ErreurMetier(422, "REQUETE_INVALIDE", message)


def valider(session: Session, cle: str, valeur: str) -> str:
    if cle == "rythme_simulateur_secondes":
        if not valeur.strip().isdigit() or not 1 <= int(valeur) <= 60:
            raise invalide("Le rythme du simulateur est un nombre entier de secondes entre 1 et 60.")
        return str(int(valeur))
    try:
        seuil = float(valeur)
    except ValueError:
        raise invalide("Un seuil est un nombre décimal entre 0 et 1.") from None
    if not 0 < seuil < 1:
        raise invalide("Un seuil est un nombre décimal entre 0 et 1.")
    autre_cle = "seuil_eleve" if cle == "seuil_moyen" else "seuil_moyen"
    autre = session.get(Parametre, autre_cle)
    if autre is not None:
        moyen, eleve = (seuil, float(autre.valeur)) if cle == "seuil_moyen" else (float(autre.valeur), seuil)
        if not moyen < eleve:
            raise invalide(f"Le seuil moyen ({moyen}) doit rester inférieur au seuil élevé ({eleve}).")
    return str(round(seuil, 4))


@routeur.get(
    "/api/parametres", response_model=list[ParametreSortie], summary="Seuils de risque et rythme du simulateur"
)
def lister_parametres(
    session: Session = Depends(session_base),
    _: UtilisateurConnecte = Depends(exiger(Role.RESPONSABLE, Role.DATA_SCIENTIST, Role.ADMIN)),
) -> list[ParametreSortie]:
    return [sortie(session, p) for p in session.scalars(select(Parametre).order_by(Parametre.cle))]


@routeur.put("/api/parametres/{cle}", response_model=ParametreSortie, summary="Modifier un paramètre")
def modifier_parametre(
    cle: str,
    demande: NouvelleValeur,
    session: Session = Depends(session_base),
    utilisateur: UtilisateurConnecte = Depends(exiger(Role.ADMIN)),
) -> ParametreSortie:
    if cle not in CLES:
        raise ErreurMetier(404, "PARAMETRE_INTROUVABLE", f"Le paramètre « {cle} » n'existe pas.")
    parametre = session.get(Parametre, cle) or Parametre(cle=cle)
    parametre.valeur = valider(session, cle, demande.valeur)
    parametre.modifie_le = datetime.now(UTC)
    parametre.modifie_par = utilisateur.id
    session.add(parametre)
    session.flush()
    return sortie(session, parametre)
