"""Entraînement, évaluation, versions et mise en service (ML-04 à ML-06), sur l'extrait versionné."""

from pathlib import Path

import numpy as np
import pytest
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from aiops.bdd import Modele
from aiops.commun import configuration as module_configuration
from aiops.commun.erreurs import ErreurMetier
from aiops.donnees.importer import importer_fichier
from aiops.modele.cible import charger_jeu
from aiops.modele.entrainer import entrainer
from aiops.modele.evaluer import mesurer
from aiops.modele.separer import separer
from aiops.modele.variables import VARIABLES_AUTORISEES
from aiops.modele.versions import charger_pipeline, mettre_en_service, modele_en_service

EXTRAIT = Path(__file__).resolve().parents[2] / "donnees" / "exemple" / "incident_event_log_extrait.csv"


@pytest.fixture
def dossier_artefacts(tmp_path, monkeypatch):
    monkeypatch.setenv("AIOPS_DOSSIER_ARTEFACTS", str(tmp_path))
    module_configuration.configuration.cache_clear()
    yield tmp_path
    module_configuration.configuration.cache_clear()


@pytest.fixture
def base_avec_extrait(base_migree: Engine) -> Engine:
    with Session(base_migree) as session, session.begin():
        importer_fichier(session, EXTRAIT.read_bytes(), EXTRAIT.name)
    return base_migree


def test_mesures_sur_un_exemple_connu():
    cible = np.array([True, True, False, False, True])
    prediction = np.array([True, False, False, True, True])
    mesures = mesurer(cible, prediction, np.array([0.9, 0.4, 0.2, 0.6, 0.8]))
    assert (mesures["precision"], mesures["recall"]) == (0.6667, 0.6667)
    assert mesures["matrice_confusion"] == {
        "vrais_positifs": 2,
        "faux_positifs": 1,
        "vrais_negatifs": 1,
        "faux_negatifs": 1,
    }


def test_trois_modeles_compares_sur_le_meme_jeu_de_test(base_avec_extrait: Engine, dossier_artefacts: Path):
    with Session(base_avec_extrait) as session, session.begin():
        modeles = entrainer(session, "extrait")
        assert [m.version for m in modeles] == ["baseline-v1", "rl-v1", "rf-v1"]
        assert len({m.metriques["tickets_test"] for m in modeles}) == 1
        for modele in modeles:
            assert modele.variables == list(VARIABLES_AUTORISEES)
            assert modele.parametres["graine"] == 42
            assert {"precision", "recall", "f1", "pr_auc", "matrice_confusion"} <= set(modele.metriques)
            assert (dossier_artefacts / modele.version / "modele.joblib").exists()
        # Une deuxième série de modèles reçoit de nouvelles versions
        assert entrainer(session, "extrait")[2].version == "rf-v2"


def test_modele_recharge_donne_les_memes_probabilites(base_avec_extrait: Engine, dossier_artefacts: Path):
    with Session(base_avec_extrait) as session, session.begin():
        entrainer(session, "extrait")
        test = separer(charger_jeu(session)).test[list(VARIABLES_AUTORISEES)]
    pipeline = charger_pipeline("rf-v1")
    assert list(pipeline.feature_names_in_) == list(VARIABLES_AUTORISEES)
    assert np.allclose(pipeline.predict_proba(test), charger_pipeline("rf-v1").predict_proba(test))


def test_valeur_jamais_vue_a_l_apprentissage_acceptee(base_avec_extrait: Engine, dossier_artefacts: Path):
    with Session(base_avec_extrait) as session, session.begin():
        entrainer(session, "extrait")
        ticket = separer(charger_jeu(session)).test[list(VARIABLES_AUTORISEES)].head(1).copy()
    ticket["categorie"] = "Catégorie jamais vue"
    ticket["groupe"] = None
    probabilite = charger_pipeline("rl-v1").predict_proba(ticket)[0, 1]
    assert 0 <= probabilite <= 1


def test_un_seul_modele_en_service(base_avec_extrait: Engine, dossier_artefacts: Path):
    with Session(base_avec_extrait) as session, session.begin():
        entrainer(session, "extrait")
        with pytest.raises(ErreurMetier) as erreur:
            modele_en_service(session)
        assert (erreur.value.status, erreur.value.code) == (503, "AUCUN_MODELE_EN_SERVICE")
        mettre_en_service(session, "rl-v1")
        mettre_en_service(session, "rf-v1")
        assert modele_en_service(session).version == "rf-v1"
        assert session.scalar(select(func.count()).where(Modele.en_service.is_(True))) == 1
        with pytest.raises(ErreurMetier) as erreur:
            mettre_en_service(session, "xx-v9")
        assert erreur.value.code == "MODELE_INTROUVABLE"
