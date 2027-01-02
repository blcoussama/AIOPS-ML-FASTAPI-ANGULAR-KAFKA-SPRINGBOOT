"""Connexion et droits (conception 8.1) : jeton JWT signé, valable 8 heures, qui porte l'identifiant et le rôle ;
chaque route vérifie le jeton puis le rôle selon le tableau des droits du cahier des charges (3.3)."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from aiops.bdd.enumerations import Role
from aiops.commun.configuration import configuration
from aiops.commun.erreurs import ErreurMetier

ALGORITHME = "HS256"
TOUS = (Role.AGENT, Role.RESPONSABLE, Role.DATA_SCIENTIST, Role.ADMIN)

porteur = HTTPBearer(auto_error=False, scheme_name="jeton", description="Jeton obtenu par POST /api/auth/jeton")


@dataclass(frozen=True)
class UtilisateurConnecte:
    id: int
    identifiant: str
    role: Role


def _cle() -> jwt.Key:
    cle = configuration().aiops_cle_jeton
    if not cle:
        raise ErreurMetier(503, "SERVICE_INDISPONIBLE", "La connexion n'est pas configurée sur ce serveur.")
    return jwt.Key.load(cle, ALGORITHME)


def creer_jeton(utilisateur: UtilisateurConnecte) -> tuple[str, datetime]:
    maintenant = datetime.now(UTC)
    expire_le = maintenant + timedelta(hours=configuration().aiops_duree_jeton_heures)
    contenu = {
        "sub": utilisateur.identifiant,
        "uid": utilisateur.id,
        "role": utilisateur.role.value,
        "iat": maintenant,
        "exp": expire_le,
    }
    return jwt.encode(contenu, _cle(), algorithm=ALGORITHME), expire_le


def utilisateur_courant(identite: HTTPAuthorizationCredentials | None = Depends(porteur)) -> UtilisateurConnecte:
    if identite is None:
        raise ErreurMetier(401, "NON_CONNECTE", "Connexion requise.")
    try:
        contenu = jwt.decode(identite.credentials, _cle(), algorithms=[ALGORITHME], options={"require": ["exp", "sub"]})
        return UtilisateurConnecte(id=int(contenu["uid"]), identifiant=contenu["sub"], role=Role(contenu["role"]))
    except (jwt.PyJWTError, KeyError, ValueError):
        raise ErreurMetier(401, "NON_CONNECTE", "Jeton invalide ou expiré : reconnectez-vous.") from None


def exiger(*roles: Role):
    """Dépendance : utilisateur connecté avec l'un des rôles donnés, sinon 401 ou 403."""

    def controle(utilisateur: UtilisateurConnecte = Depends(utilisateur_courant)) -> UtilisateurConnecte:
        if utilisateur.role not in roles:
            raise ErreurMetier(403, "ACCES_REFUSE", "Votre rôle ne donne pas accès à cette fonction.")
        return utilisateur

    return controle
