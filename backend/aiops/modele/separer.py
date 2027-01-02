"""Séparation apprentissage / test (règles 5.4-1 et 5.4-2), faite AVANT toute préparation des données.

Chronologique : les tickets les plus anciens pour apprendre, les plus récents pour tester ; tous les tickets
d'apprentissage sont ouverts avant tous les tickets de test. 80/20 est la valeur de départ de la conception,
confirmée à la validation du jeu (un an de tickets : environ 9,6 mois pour apprendre, 2,4 mois pour tester).
"""

from dataclasses import dataclass

import pandas as pd

PART_TEST = 0.2


@dataclass(frozen=True)
class Separation:
    apprentissage: pd.DataFrame
    test: pd.DataFrame

    @property
    def date_coupure(self) -> pd.Timestamp:
        return self.test["ouvert_le"].min()


def separer(jeu: pd.DataFrame, part_test: float = PART_TEST) -> Separation:
    if not 0 < part_test < 1:
        raise ValueError("La part de test doit être comprise entre 0 et 1.")
    if len(jeu) < 2:
        raise ValueError("Il faut au moins deux tickets pour séparer apprentissage et test.")
    trie = jeu.sort_values(["ouvert_le", "numero"], kind="stable").reset_index(drop=True)
    coupure = int(round(len(trie) * (1 - part_test)))
    coupure = min(max(coupure, 1), len(trie) - 1)
    # Tickets ouverts à la même minute que la coupure : tous du même côté, pour une frontière nette dans le temps
    date = trie.loc[coupure, "ouvert_le"]
    coupure = int((trie["ouvert_le"] < date).sum()) or coupure
    return Separation(apprentissage=trie.iloc[:coupure].copy(), test=trie.iloc[coupure:].copy())
