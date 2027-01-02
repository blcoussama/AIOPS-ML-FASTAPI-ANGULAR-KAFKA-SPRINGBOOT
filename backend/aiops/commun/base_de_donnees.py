"""Connexion à PostgreSQL : un moteur et une fabrique de sessions, créés à la première utilisation."""

from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from aiops.commun.configuration import configuration


@lru_cache
def moteur() -> Engine:
    return create_engine(configuration().url_base, pool_pre_ping=True)


@lru_cache
def fabrique_sessions() -> sessionmaker[Session]:
    return sessionmaker(bind=moteur(), expire_on_commit=False)
