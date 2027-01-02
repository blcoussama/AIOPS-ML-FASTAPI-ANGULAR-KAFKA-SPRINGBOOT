"""Format d'erreur commun { status, code, message, horodatage, details? } pour toutes les routes.
Une erreur interne rend 500 sans détail technique ; elle est journalisée avec un identifiant de corrélation."""

import logging
import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from aiops.commun.erreurs import ErreurMetier
from aiops.modele.variables import CHAMPS_INTERDITS

journal = logging.getLogger("aiops.api")


def reponse(status: int, code: str, message: str, details: dict[str, Any] | None = None) -> JSONResponse:
    corps: dict[str, Any] = {
        "status": status,
        "code": code,
        "message": message,
        "horodatage": datetime.now(UTC).isoformat(),
    }
    if details:
        corps["details"] = details
    return JSONResponse(status_code=status, content=corps)


def installer(app: FastAPI) -> None:
    @app.exception_handler(ErreurMetier)
    async def erreur_metier(_: Request, erreur: ErreurMetier) -> JSONResponse:
        return reponse(erreur.status, erreur.code, erreur.message, erreur.details)

    @app.exception_handler(RequestValidationError)
    async def erreur_validation(_: Request, erreur: RequestValidationError) -> JSONResponse:
        problemes = [{"champ": ".".join(str(p) for p in e["loc"][1:]), "probleme": e["msg"]} for e in erreur.errors()]
        interdits = sorted(
            {str(e["loc"][-1]) for e in erreur.errors() if e["type"] == "extra_forbidden"} & CHAMPS_INTERDITS
        )
        if interdits:
            message = f"Champ(s) non connu(s) à l'ouverture d'un ticket : {', '.join(interdits)}."
            return reponse(422, "CHAMP_INTERDIT", message, {"champs": interdits})
        return reponse(422, "REQUETE_INVALIDE", "La requête n'est pas conforme.", {"erreurs": problemes})

    @app.exception_handler(HTTPException)
    async def erreur_http(_: Request, erreur: HTTPException) -> JSONResponse:
        codes = {404: "RESSOURCE_INTROUVABLE", 405: "METHODE_NON_AUTORISEE"}
        return reponse(erreur.status_code, codes.get(erreur.status_code, "REQUETE_INVALIDE"), str(erreur.detail))

    @app.exception_handler(Exception)
    async def erreur_interne(_: Request, erreur: Exception) -> JSONResponse:
        identifiant = uuid.uuid4().hex[:12]
        journal.exception("Erreur interne %s", identifiant, exc_info=erreur)
        return reponse(500, "ERREUR_INTERNE", "Erreur interne du serveur.", {"correlation": identifiant})
