"""Seuils des classes de risque (ML-08, règles 5.5-1 et 5.5-2).

Règle écrite, appliquée à l'entraînement de chaque modèle :
1. La fin de la période d'apprentissage (ses 20 % les plus récents) sert de période de VALIDATION ; le modèle est
   réentraîné sur le début seulement, pour que les seuils ne soient jamais choisis sur le jeu de test.
2. Seuil « élevé » : la probabilité qui donne le meilleur F1 de la classe « SLA dépassé » sur la validation.
3. Seuil « moyen » : la plus haute probabilité qui détecte encore 90 % des dépassements de la validation
   (recall ≥ 0,9), toujours au-dessous du seuil élevé.
Les résultats par classe sont ensuite mesurés sur le jeu de test et publiés. L'administrateur peut modifier
les seuils (paramètres `seuil_moyen` et `seuil_eleve`).
"""

from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve
from sqlalchemy.orm import Session

from aiops.bdd import Parametre
from aiops.bdd.enumerations import ClasseRisque

RECALL_SEUIL_MOYEN = 0.9
ECART_MINIMAL = 0.01


def classe_risque(probabilite: float, seuil_moyen: float, seuil_eleve: float) -> ClasseRisque:
    if probabilite >= seuil_eleve:
        return ClasseRisque.ELEVE
    if probabilite >= seuil_moyen:
        return ClasseRisque.MOYEN
    return ClasseRisque.FAIBLE


def proposer_seuils(cible: np.ndarray, probabilite: np.ndarray) -> dict[str, float]:
    precision, recall, seuils = precision_recall_curve(cible, probabilite)
    precision, recall = precision[:-1], recall[:-1]
    f1 = np.divide(
        2 * precision * recall, precision + recall, out=np.zeros_like(precision), where=precision + recall > 0
    )
    seuil_eleve = float(seuils[int(np.argmax(f1))])
    candidats = seuils[recall >= RECALL_SEUIL_MOYEN]
    seuil_moyen = float(candidats.max()) if len(candidats) else float(seuils.min())
    seuil_moyen = min(seuil_moyen, seuil_eleve - ECART_MINIMAL)
    return {"seuil_moyen": round(max(seuil_moyen, 0.0), 4), "seuil_eleve": round(seuil_eleve, 4)}


def resultats_par_classe(cible: np.ndarray, probabilite: np.ndarray, seuils: dict[str, float]) -> dict[str, Any]:
    classes = pd.Series([classe_risque(p, seuils["seuil_moyen"], seuils["seuil_eleve"]).value for p in probabilite])
    tableau = pd.DataFrame({"classe": classes, "depasse": np.asarray(cible, dtype=bool)})
    resultats = {}
    for classe in ClasseRisque:
        sous = tableau[tableau["classe"] == classe.value]
        resultats[classe.value] = {
            "tickets": int(len(sous)),
            "taux_depassement": round(float(sous["depasse"].mean()), 4) if len(sous) else None,
        }
    return resultats


def installer_seuils(session: Session, seuils: dict[str, float], modifie_par: int | None = None) -> None:
    for cle in ("seuil_moyen", "seuil_eleve"):
        parametre = session.get(Parametre, cle) or Parametre(cle=cle)
        parametre.valeur = str(seuils[cle])
        parametre.modifie_par = modifie_par
        session.add(parametre)
    session.flush()


def lire_seuils(session: Session) -> dict[str, float] | None:
    valeurs = {cle: session.get(Parametre, cle) for cle in ("seuil_moyen", "seuil_eleve")}
    if any(p is None for p in valeurs.values()):
        return None
    return {cle: float(p.valeur) for cle, p in valeurs.items()}
