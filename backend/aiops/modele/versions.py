"""Versions du modèle (ML-06, règles 5.4-6 et 5.4-7) : sauvegarde du pipeline complet, enregistrement dans
`modeles`, mise en service (une seule version à la fois) et rechargement."""

from datetime import datetime
from pathlib import Path
from typing import Any

import joblib
from sklearn.pipeline import Pipeline
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from aiops.bdd import Modele
from aiops.bdd.enumerations import Algorithme
from aiops.commun.configuration import configuration
from aiops.commun.erreurs import ErreurMetier

PREFIXES = {Algorithme.BASELINE: "baseline", Algorithme.REGRESSION_LOGISTIQUE: "rl", Algorithme.RANDOM_FOREST: "rf"}


def prochaine_version(session: Session, algorithme: Algorithme) -> str:
    prefixe = PREFIXES[algorithme]
    existantes = session.scalars(select(Modele.version).where(Modele.algorithme == algorithme)).all()
    numeros = [int(v.rsplit("-v", 1)[1]) for v in existantes if v.rsplit("-v", 1)[-1].isdigit()]
    return f"{prefixe}-v{max(numeros, default=0) + 1}"


def chemin_artefact(version: str) -> Path:
    return configuration().aiops_dossier_artefacts / version / "modele.joblib"


def enregistrer(
    session: Session,
    pipeline: Pipeline,
    algorithme: Algorithme,
    version_jeu: str,
    variables: list[str],
    parametres: dict[str, Any],
    metriques: dict[str, Any],
    entraine_le: datetime,
) -> Modele:
    version = prochaine_version(session, algorithme)
    chemin = chemin_artefact(version)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, chemin)
    modele = Modele(
        version=version,
        algorithme=algorithme,
        entraine_le=entraine_le,
        version_jeu=version_jeu,
        variables=variables,
        parametres=parametres,
        metriques=metriques,
        chemin_artefact=f"artefacts/{version}/modele.joblib",
        en_service=False,
    )
    session.add(modele)
    session.flush()
    return modele


def mettre_en_service(session: Session, version: str) -> Modele:
    modele = session.get(Modele, version)
    if modele is None:
        raise ErreurMetier(404, "MODELE_INTROUVABLE", f"Le modèle {version} n'existe pas.")
    session.execute(update(Modele).where(Modele.en_service.is_(True)).values(en_service=False))
    session.flush()
    modele.en_service = True
    session.flush()
    # Les seuils proposés pour ce modèle deviennent les seuils en vigueur (modifiables ensuite par l'administrateur)
    if "seuils" in modele.metriques:
        from aiops.modele.seuils import installer_seuils

        installer_seuils(session, modele.metriques["seuils"])
    return modele


def modele_en_service(session: Session) -> Modele:
    modele = session.scalar(select(Modele).where(Modele.en_service.is_(True)))
    if modele is None:
        message = "Aucun modèle n'est en service : la prédiction est impossible."
        raise ErreurMetier(503, "AUCUN_MODELE_EN_SERVICE", message)
    return modele


def charger_pipeline(version: str) -> Pipeline:
    chemin = chemin_artefact(version)
    if not chemin.exists():
        raise ErreurMetier(503, "AUCUN_MODELE_EN_SERVICE", f"Le fichier du modèle {version} est introuvable.")
    return joblib.load(chemin)
