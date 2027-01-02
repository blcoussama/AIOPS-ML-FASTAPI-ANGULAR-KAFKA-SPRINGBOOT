"""Le schéma créé par les migrations : tables, contraintes, valeurs initiales, retour arrière (DO-07)."""

from datetime import UTC, datetime

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import Engine, inspect, text
from sqlalchemy.exc import IntegrityError

from aiops.bdd import Base
from tests.conftest import configuration_alembic

TABLES = {"imports", "tickets_bruts", "tickets", "modeles", "predictions", "utilisateurs", "parametres"}


def inserer_import(connexion) -> int:
    return connexion.execute(
        text(
            "INSERT INTO imports (fichier, lignes_lues, lignes_acceptees, lignes_rejetees, doublons) "
            "VALUES ('essai.csv', 1, 1, 0, 0) RETURNING id"
        )
    ).scalar_one()


def inserer_modele(connexion, version: str, en_service: bool) -> None:
    connexion.execute(
        text(
            "INSERT INTO modeles (version, algorithme, entraine_le, version_jeu, variables, parametres, metriques,"
            " chemin_artefact, en_service) VALUES (:v, 'RANDOM_FOREST', now(), 'uci-498', '[]', '{}', '{}',"
            " 'artefacts/x/modele.joblib', :s)"
        ),
        {"v": version, "s": en_service},
    )


def test_migration_cree_les_sept_tables(base_migree: Engine):
    assert TABLES <= set(inspect(base_migree).get_table_names())


def test_tables_python_identiques_a_la_migration(base_migree: Engine):
    with base_migree.connect() as connexion:
        differences = compare_metadata(MigrationContext.configure(connexion), Base.metadata)
    assert differences == []


def test_rythme_du_simulateur_initialise_a_2_secondes(base_migree: Engine):
    with base_migree.connect() as connexion:
        valeur = connexion.execute(text("SELECT valeur FROM parametres WHERE cle = 'rythme_simulateur_secondes'"))
        assert valeur.scalar_one() == "2"


def test_resolution_avant_ouverture_refusee(base_migree: Engine):
    with pytest.raises(IntegrityError, match="ck_tickets_resolution_apres_ouverture"):
        with base_migree.begin() as connexion:
            import_id = inserer_import(connexion)
            connexion.execute(
                text(
                    "INSERT INTO tickets (numero, ouvert_le, resolu_le, priorite, statut, categorie,"
                    " valeurs_origine, import_id) VALUES ('INC1', :o, :r, 'MOYENNE', 'FERME', 'c', '{}', :i)"
                ),
                {"o": datetime(2016, 3, 1, 10, tzinfo=UTC), "r": datetime(2016, 3, 1, 9, tzinfo=UTC), "i": import_id},
            )


def test_un_seul_modele_en_service(base_migree: Engine):
    with base_migree.begin() as connexion:
        inserer_modele(connexion, "rf-v1", en_service=True)
        inserer_modele(connexion, "rl-v1", en_service=False)
    with pytest.raises(IntegrityError, match="uq_modeles_un_seul_en_service"):
        with base_migree.begin() as connexion:
            inserer_modele(connexion, "rf-v2", en_service=True)


def test_evenement_note_une_seule_fois(base_migree: Engine):
    requete = text(
        "INSERT INTO predictions (numero_ticket, entrees, probabilite, classe_risque, version_modele, origine,"
        " evenement_id) VALUES ('INC1', '{}', 0.78, 'ELEVE', 'rf-v1', 'TEMPS_REEL', 'evt-1')"
    )
    with base_migree.begin() as connexion:
        inserer_modele(connexion, "rf-v1", en_service=True)
        connexion.execute(requete)
    with pytest.raises(IntegrityError, match="uq_predictions_evenement_id"):
        with base_migree.begin() as connexion:
            connexion.execute(requete)


def test_probabilite_hors_bornes_refusee(base_migree: Engine):
    with pytest.raises(IntegrityError, match="ck_predictions_probabilite_entre_0_et_1"):
        with base_migree.begin() as connexion:
            inserer_modele(connexion, "rf-v1", en_service=True)
            connexion.execute(
                text(
                    "INSERT INTO predictions (entrees, probabilite, classe_risque, version_modele, origine)"
                    " VALUES ('{}', 1.5, 'ELEVE', 'rf-v1', 'DEMANDE')"
                )
            )


def test_valeur_enumeree_inconnue_refusee(base_migree: Engine):
    with pytest.raises(Exception, match="priorite"):
        with base_migree.begin() as connexion:
            import_id = inserer_import(connexion)
            connexion.execute(
                text(
                    "INSERT INTO tickets (numero, ouvert_le, priorite, statut, categorie, valeurs_origine, import_id)"
                    " VALUES ('INC2', now(), 'URGENTE', 'NOUVEAU', 'c', '{}', :i)"
                ),
                {"i": import_id},
            )


def test_retour_arriere_retire_tout_le_schema(base_migree: Engine):
    with base_migree.begin() as connexion:
        command.downgrade(configuration_alembic(connexion), "base")
    with base_migree.connect() as connexion:
        tables = set(inspect(connexion).get_table_names())
        types = connexion.execute(text("SELECT typname FROM pg_type WHERE typtype = 'e'")).scalars().all()
    assert not (TABLES & tables)
    assert types == []
