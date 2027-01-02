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


def client_pour(moteur: Engine) -> TestClient:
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
    return TestClient(app, raise_server_exceptions=False)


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
