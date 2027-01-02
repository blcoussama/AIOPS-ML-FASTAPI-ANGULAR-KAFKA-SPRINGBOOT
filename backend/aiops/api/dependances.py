"""Dépendances communes : une session de base par requête, validée à la fin si tout s'est bien passé."""

from collections.abc import Iterator

from sqlalchemy.orm import Session

from aiops.commun.base_de_donnees import fabrique_sessions


def session_base() -> Iterator[Session]:
    with fabrique_sessions()() as session:
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
