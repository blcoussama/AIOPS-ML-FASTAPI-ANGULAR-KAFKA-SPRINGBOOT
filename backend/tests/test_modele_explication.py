"""Explication des facteurs de risque (ML-07) — un seul entraînement pour toutes les vérifications."""

from sqlalchemy.orm import Session

from aiops.modele.cible import charger_jeu
from aiops.modele.entrainer import entrainer
from aiops.modele.explication import JOURS, facteurs
from aiops.modele.separer import separer
from aiops.modele.variables import VARIABLES_AUTORISEES
from aiops.modele.versions import charger_pipeline
from tests.test_modele_entrainement import base_avec_extrait, dossier_artefacts  # noqa: F401  (fixtures)


def test_importances_et_facteurs_de_risque(base_avec_extrait, dossier_artefacts):  # noqa: F811
    with Session(base_avec_extrait) as session, session.begin():
        importances = [m.metriques["importance_variables"] for m in entrainer(session, "extrait")]
        test = separer(charger_jeu(session)).test[list(VARIABLES_AUTORISEES)]

    # Chaque version du modèle a l'importance de chacune de ses variables
    assert all(set(importance) == set(VARIABLES_AUTORISEES) for importance in importances)

    # Facteurs d'une prédiction, au format FacteurRisque, du plus au moins influent
    resultat = facteurs(charger_pipeline("rf-v1"), test.iloc[[0]], nombre=3)
    assert len(resultat) == 3
    assert all(set(f) == {"variable", "valeur", "contribution"} for f in resultat)
    contributions = [abs(f["contribution"]) for f in resultat]
    assert contributions == sorted(contributions, reverse=True)

    # Une variable déjà manquante ne contribue pas ; la date est rendue en français
    ticket = test.iloc[[0]].copy()
    ticket["groupe"] = None
    detail = {f["variable"]: f for f in facteurs(charger_pipeline("rl-v1"), ticket, nombre=6)}
    assert detail["groupe"]["contribution"] == 0.0 and detail["groupe"]["valeur"] is None
    assert detail["ouvert_le"]["valeur"].split()[0] in JOURS
