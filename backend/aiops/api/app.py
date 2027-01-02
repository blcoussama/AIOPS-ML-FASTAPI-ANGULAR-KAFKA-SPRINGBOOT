"""Application FastAPI. Lancement : uvicorn aiops.api.app:app --port 8000 (documentation sur /docs)."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from aiops.api import erreurs
from aiops.api.routes import authentification, imports, indicateurs, modeles, parametres, predictions, sante, tickets
from aiops.commun.configuration import configuration


def creer_app() -> FastAPI:
    app = FastAPI(
        title="AIOps — API",
        version="1.0.0",
        description="Prédiction du risque de dépassement SLA des tickets d'incidents, à leur ouverture. "
        "Aide à la décision : aucune action n'est exécutée à partir d'une prédiction.",
        docs_url="/docs",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[o.strip() for o in configuration().aiops_origines.split(",") if o.strip()],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    erreurs.installer(app)
    for module in (authentification, sante, imports, tickets, indicateurs, predictions, modeles, parametres):
        app.include_router(module.routeur)
    return app


app = creer_app()
