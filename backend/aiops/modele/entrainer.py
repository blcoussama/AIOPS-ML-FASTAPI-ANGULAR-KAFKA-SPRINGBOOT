"""Entraînement et comparaison des trois modèles (ML-04 à ML-06).

Étapes : jeu d'apprentissage (tickets dont la cible est connue) → séparation chronologique AVANT toute préparation
→ un pipeline par modèle (préparation + modèle) ajusté sur l'apprentissage seulement → mesures sur le MÊME jeu de test
→ sauvegarde versionnée et enregistrement dans `modeles`. Graine aléatoire fixée et enregistrée (5.4-7).

Commande : python -m aiops.modele.entrainer [--version-jeu <texte>] [--mettre-en-service <algorithme>]
"""

import argparse
from datetime import UTC, datetime
from typing import Any

from sklearn.base import clone
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sqlalchemy.orm import Session

from aiops.bdd import Modele
from aiops.bdd.enumerations import Algorithme
from aiops.modele.cible import charger_jeu
from aiops.modele.evaluer import mesurer
from aiops.modele.explication import importance_globale
from aiops.modele.preparation import creer_preparation
from aiops.modele.separer import PART_TEST, separer
from aiops.modele.seuils import proposer_seuils, resultats_par_classe
from aiops.modele.variables import CIBLE, VARIABLES_AUTORISEES, verifier_variables
from aiops.modele.versions import enregistrer, mettre_en_service

GRAINE = 42


def modeles_a_comparer() -> dict[Algorithme, tuple[Any, dict[str, Any]]]:
    """Chaque modèle avec ses paramètres ; le déséquilibre des classes est compensé par pondération."""
    parametres_rl = {"class_weight": "balanced", "max_iter": 2000}
    parametres_rf = {
        "n_estimators": 300,
        "min_samples_leaf": 5,
        "class_weight": "balanced",
        "random_state": GRAINE,
        "n_jobs": -1,
    }
    return {
        Algorithme.BASELINE: (DummyClassifier(strategy="most_frequent"), {"strategy": "most_frequent"}),
        Algorithme.REGRESSION_LOGISTIQUE: (LogisticRegression(**parametres_rl), parametres_rl),
        Algorithme.RANDOM_FOREST: (RandomForestClassifier(**parametres_rf), parametres_rf),
    }


def entrainer(session: Session, version_jeu: str = "uci-498-2019-07-14") -> list[Modele]:
    verifier_variables(VARIABLES_AUTORISEES)
    jeu = charger_jeu(session)
    separation = separer(jeu, PART_TEST)
    x_app, y_app = separation.apprentissage[list(VARIABLES_AUTORISEES)], separation.apprentissage[CIBLE]
    x_test, y_test = separation.test[list(VARIABLES_AUTORISEES)], separation.test[CIBLE]
    maintenant = datetime.now(UTC)
    modeles = []
    for algorithme, (estimateur, parametres) in modeles_a_comparer().items():
        pipeline = Pipeline([("preparation", creer_preparation()), ("modele", estimateur)])
        pipeline.fit(x_app, y_app)
        probabilite = pipeline.predict_proba(x_test)[:, list(pipeline.classes_).index(True)]
        metriques = mesurer(y_test.to_numpy(), pipeline.predict(x_test), probabilite)
        metriques["tickets_apprentissage"] = int(len(x_app))
        metriques["date_coupure"] = separation.date_coupure.isoformat()
        metriques["importance_variables"] = importance_globale(pipeline, x_test, y_test)
        # Seuils choisis sur la fin de l'apprentissage (validation), jamais sur le test (aiops.modele.seuils)
        validation = separer(separation.apprentissage, PART_TEST)
        pipeline_validation = clone(pipeline).fit(
            validation.apprentissage[list(VARIABLES_AUTORISEES)], validation.apprentissage[CIBLE]
        )
        probabilite_validation = pipeline_validation.predict_proba(validation.test[list(VARIABLES_AUTORISEES)])[
            :, list(pipeline_validation.classes_).index(True)
        ]
        seuils = proposer_seuils(validation.test[CIBLE].to_numpy(), probabilite_validation)
        metriques["seuils"] = seuils
        metriques["classes_test"] = resultats_par_classe(y_test.to_numpy(), probabilite, seuils)
        modeles.append(
            enregistrer(
                session,
                pipeline,
                algorithme,
                version_jeu,
                list(VARIABLES_AUTORISEES),
                parametres | {"graine": GRAINE, "part_test": PART_TEST},
                metriques,
                maintenant,
            )
        )
    return modeles


def tableau(modeles: list[Modele]) -> str:
    lignes = ["| Version | Algorithme | Precision | Recall | F1 | PR-AUC | VP | FP | VN | FN |", "| --- " * 10 + "|"]
    for m in modeles:
        mc = m.metriques["matrice_confusion"]
        lignes.append(
            f"| {m.version} | {m.algorithme.value} | {m.metriques['precision']:.3f} | {m.metriques['recall']:.3f} "
            f"| {m.metriques['f1']:.3f} | {m.metriques['pr_auc']:.3f} | {mc['vrais_positifs']} | {mc['faux_positifs']} "
            f"| {mc['vrais_negatifs']} | {mc['faux_negatifs']} |"
        )
    return "\n".join(lignes)


def main() -> None:
    from aiops.commun.base_de_donnees import fabrique_sessions

    parametres = argparse.ArgumentParser(description="Entraîne et compare les trois modèles.")
    parametres.add_argument("--version-jeu", default="uci-498-2019-07-14")
    parametres.add_argument("--mettre-en-service", choices=[a.value for a in Algorithme], default=None)
    arguments = parametres.parse_args()
    with fabrique_sessions()() as session, session.begin():
        modeles = entrainer(session, arguments.version_jeu)
        print(tableau(modeles))
        if arguments.mettre_en_service:
            choisi = next(m for m in modeles if m.algorithme.value == arguments.mettre_en_service)
            mettre_en_service(session, choisi.version)
            print(f"Modèle en service : {choisi.version}")


if __name__ == "__main__":
    main()
