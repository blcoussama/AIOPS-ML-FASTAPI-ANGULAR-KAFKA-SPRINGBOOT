"""Exécution des migrations : l'adresse de la base vient de la configuration (variables d'environnement)."""

from alembic import context
from sqlalchemy import create_engine

from aiops.bdd import Base
from aiops.commun.configuration import configuration

metadonnees = Base.metadata


def executer_hors_ligne() -> None:
    context.configure(url=configuration().url_base, target_metadata=metadonnees, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def executer_en_ligne() -> None:
    connexion_existante = context.config.attributes.get("connexion")
    if connexion_existante is not None:
        # Les tests fournissent leur propre connexion
        context.configure(connection=connexion_existante, target_metadata=metadonnees)
        with context.begin_transaction():
            context.run_migrations()
        return
    moteur = create_engine(configuration().url_base)
    with moteur.connect() as connexion:
        context.configure(connection=connexion, target_metadata=metadonnees)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    executer_hors_ligne()
else:
    executer_en_ligne()
