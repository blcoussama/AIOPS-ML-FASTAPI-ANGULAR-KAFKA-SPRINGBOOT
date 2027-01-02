"""Client de test de l'API branché sur la base temporaire des tests."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from aiops.api.app import creer_app
from aiops.api.dependances import session_base
from aiops.modele import en_service
from aiops.modele.entrainer import entrainer
from aiops.modele.versions import mettre_en_service

MOTS_DE_PASSE = {
    "agent": "essai-agent",
    "responsable": "essai-responsable",
    "data-scientist": "essai-data_scientist",
    "admin": "essai-admin",
}


def connecter(client: TestClient, identifiant: str) -> TestClient:
    """Connecte le client avec un compte de démonstration (jeton ajouté à chaque appel)."""
    reponse = client.post(
        "/api/auth/jeton", json={"identifiant": identifiant, "mot_de_passe": MOTS_DE_PASSE[identifiant]}
    )
    assert reponse.status_code == 200, reponse.text
    client.headers["Authorization"] = f"Bearer {reponse.json()['jeton']}"
    return client


def client_pour(moteur: Engine, identifiant: str | None = "admin") -> TestClient:
    app = creer_app()

    def session_test() -> Iterator[Session]:
        with Session(moteur) as session:
            try:
                yield session
                session.commit()
            except Exception:
                session.rollback()
                raise

    app.dependency_overrides[session_base] = session_test
    client = TestClient(app, raise_server_exceptions=False)
    return connecter(client, identifiant) if identifiant else client


@pytest.fixture
def client(base_migree: Engine) -> TestClient:
    return client_pour(base_migree)


@pytest.fixture
def client_avec_modele(base_avec_extrait: Engine, dossier_artefacts) -> TestClient:
    en_service._pipeline.cache_clear()
    with Session(base_avec_extrait) as session, session.begin():
        entrainer(session, "extrait")
        mettre_en_service(session, "rf-v1")
    yield client_pour(base_avec_extrait)
    en_service._pipeline.cache_clear()
