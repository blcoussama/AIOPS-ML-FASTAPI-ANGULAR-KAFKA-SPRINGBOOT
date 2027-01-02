"""Seuils des classes de risque (ML-08)."""

import numpy as np
import pytest
from sqlalchemy.orm import Session

from aiops.bdd.enumerations import ClasseRisque
from aiops.modele.entrainer import entrainer
from aiops.modele.seuils import classe_risque, lire_seuils, proposer_seuils, resultats_par_classe
from aiops.modele.versions import mettre_en_service
from tests.test_modele_entrainement import base_avec_extrait, dossier_artefacts  # noqa: F401  (fixtures)


@pytest.mark.parametrize(
    ("probabilite", "classe"),
    [(0.1, ClasseRisque.FAIBLE), (0.3, ClasseRisque.MOYEN), (0.49, ClasseRisque.MOYEN), (0.5, ClasseRisque.ELEVE)],
)
def test_classe_d_une_probabilite(probabilite, classe):
    assert classe_risque(probabilite, 0.3, 0.5) is classe


def test_seuils_proposes_ordonnes_et_recall_du_seuil_moyen():
    generateur = np.random.default_rng(42)
    cible = generateur.random(2000) < 0.3
    probabilite = np.clip(cible * 0.35 + generateur.random(2000) * 0.6, 0, 1)
    seuils = proposer_seuils(cible, probabilite)
    assert 0 <= seuils["seuil_moyen"] < seuils["seuil_eleve"] <= 1
    detectes = (probabilite[cible] >= seuils["seuil_moyen"]).mean()
    assert detectes >= 0.9


def test_resultats_par_classe():
    resultats = resultats_par_classe(
        np.array([True, False, True, False]), np.array([0.9, 0.6, 0.4, 0.1]), {"seuil_moyen": 0.3, "seuil_eleve": 0.5}
    )
    assert resultats["ELEVE"] == {"tickets": 2, "taux_depassement": 0.5}
    assert resultats["MOYEN"] == {"tickets": 1, "taux_depassement": 1.0}
    assert resultats["FAIBLE"] == {"tickets": 1, "taux_depassement": 0.0}


def test_mise_en_service_installe_les_seuils_du_modele(base_avec_extrait, dossier_artefacts):  # noqa: F811
    with Session(base_avec_extrait) as session, session.begin():
        assert lire_seuils(session) is None
        modeles = {m.version: m.metriques for m in entrainer(session, "extrait")}
        assert set(modeles["rf-v1"]["classes_test"]) == {"FAIBLE", "MOYEN", "ELEVE"}
        mettre_en_service(session, "rf-v1")
        seuils = lire_seuils(session)
    assert seuils == modeles["rf-v1"]["seuils"]
    assert seuils["seuil_moyen"] < seuils["seuil_eleve"]
