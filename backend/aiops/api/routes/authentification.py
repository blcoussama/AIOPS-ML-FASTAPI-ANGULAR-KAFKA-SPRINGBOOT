from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from aiops.api.dependances import session_base
from aiops.api.schemas import Identifiants, Jeton
from aiops.api.securite import UtilisateurConnecte, creer_jeton
from aiops.bdd import Utilisateur
from aiops.commun.comptes import verifier
from aiops.commun.erreurs import ErreurMetier

routeur = APIRouter(tags=["Authentification"])


@routeur.post("/api/auth/jeton", response_model=Jeton, summary="Se connecter et obtenir un jeton")
def obtenir_jeton(identifiants: Identifiants, session: Session = Depends(session_base)) -> Jeton:
    compte = session.scalar(select(Utilisateur).where(Utilisateur.identifiant == identifiants.identifiant))
    # Même réponse pour un identifiant inconnu et un mauvais mot de passe
    if compte is None or not verifier(identifiants.mot_de_passe, compte.mot_de_passe):
        raise ErreurMetier(401, "IDENTIFIANTS_INVALIDES", "Identifiant ou mot de passe incorrect.")
    utilisateur = UtilisateurConnecte(id=compte.id, identifiant=compte.identifiant, role=compte.role)
    jeton, expire_le = creer_jeton(utilisateur)
    return Jeton(jeton=jeton, expire_le=expire_le, identifiant=compte.identifiant, role=compte.role)
