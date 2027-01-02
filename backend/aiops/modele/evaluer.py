"""Évaluation sur le jeu de test (règle 5.4-4) : precision, recall et F1 de la classe « SLA dépassé »,
matrice de confusion, PR-AUC. Les résultats sont publiés tels qu'ils sont mesurés (5.4-5)."""

from typing import Any

import numpy as np
from sklearn.metrics import average_precision_score, confusion_matrix, f1_score, precision_score, recall_score


def mesurer(cible: np.ndarray, prediction: np.ndarray, probabilite: np.ndarray) -> dict[str, Any]:
    vn, fp, fn, vp = confusion_matrix(cible, prediction, labels=[False, True]).ravel()
    return {
        "precision": round(float(precision_score(cible, prediction, zero_division=0)), 4),
        "recall": round(float(recall_score(cible, prediction, zero_division=0)), 4),
        "f1": round(float(f1_score(cible, prediction, zero_division=0)), 4),
        "pr_auc": round(float(average_precision_score(cible, probabilite)), 4),
        "matrice_confusion": {
            "vrais_positifs": int(vp),
            "faux_positifs": int(fp),
            "vrais_negatifs": int(vn),
            "faux_negatifs": int(fn),
        },
        "tickets_test": int(len(cible)),
        "taux_depassement_test": round(float(np.mean(cible)), 4),
    }
