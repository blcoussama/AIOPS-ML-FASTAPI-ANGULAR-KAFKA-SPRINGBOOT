"""Fixtures communes. Les tests de base de données créent leur propre base temporaire sur le serveur
désigné par AIOPS_DATABASE_URL (jamais la base aiops elle-même), puis la suppriment à la fin."""

import os
import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Connection, Engine, create_engine, text
from sqlalchemy.engine import make_url

RACINE_BACKEND = Path(__file__).resolve().parents[1]

# Valeurs de test uniquement (aucun secret réel) : clé des jetons et mots de passe des comptes de démonstration
os.environ.setdefault("AIOPS_CLE_JETON", "cle-de-test-uniquement-pour-pytest-0123456789")
for _role in ("AGENT", "RESPONSABLE", "DATA_SCIENTIST", "ADMIN"):
    os.environ.setdefault(f"AIOPS_MDP_{_role}", f"essai-{_role.lower()}")


@pytest.fixture(scope="session")
def moteur_test() -> Iterator[Engine]:
    adresse = os.environ.get("AIOPS_DATABASE_URL")
    if not adresse:
        pytest.skip("AIOPS_DATABASE_URL absent : tests de base de données non lancés")
    serveur = make_url(adresse)
    nom = f"aiops_tests_{uuid.uuid4().hex[:8]}"
    administration = create_engine(serveur.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with administration.connect() as connexion:
        connexion.execute(text(f'CREATE DATABASE "{nom}"'))
    moteur = create_engine(serveur.set(database=nom))
    try:
        yield moteur
    finally:
        moteur.dispose()
        with administration.connect() as connexion:
            connexion.execute(text(f'DROP DATABASE IF EXISTS "{nom}" WITH (FORCE)'))
        administration.dispose()


def configuration_alembic(connexion: Connection) -> Config:
    configuration = Config(str(RACINE_BACKEND / "alembic.ini"))
    configuration.attributes["connexion"] = connexion
    return configuration


@pytest.fixture
def base_migree(moteur_test: Engine) -> Iterator[Engine]:
    """Base remise à neuf puis migrée jusqu'à la dernière révision, pour chaque test."""
    with moteur_test.begin() as connexion:
        command.downgrade(configuration_alembic(connexion), "base")
        command.upgrade(configuration_alembic(connexion), "head")
    yield moteur_test
