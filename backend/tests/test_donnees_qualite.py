"""Rapport de qualité d'un import (DO-08)."""

import pytest
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from aiops.commun.erreurs import ErreurMetier
from aiops.donnees.importer import importer_fichier
from aiops.donnees.qualite import rapport_qualite
from tests.test_donnees_controles import csv_de, evenement


def test_rapport_de_qualite_d_un_import(base_migree: Engine):
    lignes = [
        evenement(number="INC1", made_sla="false", category="?", contact_type="Phone"),
        evenement(number="INC2", assignment_group="?", contact_type="Email"),
        evenement(number="INC3", resolved_at="?", opened_at="1/1/2016 00:00"),
        evenement(number="INC4", opened_at="1/1/2016 00:00", resolved_at="1/5/2016 00:00"),
        evenement(number="INC4", opened_at="1/1/2016 00:00", resolved_at="1/5/2016 00:00"),  # doublon strict
    ]
    with Session(base_migree) as session, session.begin():
        import_id = importer_fichier(session, csv_de(lignes), "essai.csv").id
        rapport = rapport_qualite(session)
    assert rapport["import_id"] == import_id
    assert rapport["lignes"] == 4
    assert rapport["doublons"] == 1
    assert rapport["completude"]["categorie"] == 75.0
    assert rapport["completude"]["groupe"] == 75.0
    assert rapport["completude"]["resolu_le"] == 75.0
    assert rapport["repartitions"]["canal"] == {"telephone": 3, "email": 1}
    assert rapport["cible"] == {"tickets_avec_cible": 4, "taux_depassement": 25.0}
    assert rapport["durees_aberrantes"] == 1
    assert rapport["jeu_simule"] is False


def test_rapport_sans_import(base_migree: Engine):
    with Session(base_migree) as session, pytest.raises(ErreurMetier) as erreur:
        rapport_qualite(session)
    assert (erreur.value.status, erreur.value.code) == (404, "AUCUN_IMPORT")


def test_rapport_d_un_import_inconnu(base_migree: Engine):
    with Session(base_migree) as session, pytest.raises(ErreurMetier) as erreur:
        rapport_qualite(session, 999)
    assert erreur.value.code == "IMPORT_INTROUVABLE"
