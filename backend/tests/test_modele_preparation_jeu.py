"""Cible, variables autorisées et séparation chronologique (ML-01 à ML-03)."""

import pandas as pd
import pytest
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from aiops.commun.erreurs import ErreurMetier
from aiops.donnees.importer import importer_fichier
from aiops.modele.cible import charger_jeu
from aiops.modele.separer import separer
from aiops.modele.variables import CHAMPS_INTERDITS, VARIABLES_AUTORISEES, verifier_variables
from tests.test_donnees_controles import csv_de, evenement


def jeu_fictif(n: int) -> pd.DataFrame:
    dates = pd.date_range("2016-03-01", periods=n, freq="h", tz="UTC")
    return pd.DataFrame(
        {
            "numero": [f"INC{i:04d}" for i in range(n)],
            "ouvert_le": dates[::-1],  # volontairement dans le désordre
            "priorite": "MOYENNE",
            "sla_depasse": [i % 3 == 0 for i in range(n)],
        }
    )


def test_aucun_champ_interdit_dans_les_variables_autorisees():
    assert not set(VARIABLES_AUTORISEES) & CHAMPS_INTERDITS


@pytest.mark.parametrize("champ", ["resolu_le", "duree_resolution_minutes", "statut", "sla_depasse", "made_sla"])
def test_champ_posterieur_a_l_ouverture_refuse(champ):
    with pytest.raises(ErreurMetier) as erreur:
        verifier_variables(["priorite", champ])
    assert erreur.value.code == "CHAMP_INTERDIT"


def test_variable_inconnue_refusee():
    with pytest.raises(ErreurMetier, match="inconnue"):
        verifier_variables(["priorite", "couleur"])


def test_separation_chronologique_80_20_sans_chevauchement():
    separation = separer(jeu_fictif(100))
    assert (len(separation.apprentissage), len(separation.test)) == (80, 20)
    assert separation.apprentissage["ouvert_le"].max() < separation.test["ouvert_le"].min()
    assert not set(separation.apprentissage["numero"]) & set(separation.test["numero"])


def test_tickets_de_la_meme_minute_du_meme_cote():
    jeu = jeu_fictif(10)
    jeu.loc[:, "ouvert_le"] = pd.Timestamp("2016-03-01 10:00", tz="UTC")
    jeu.loc[8:, "ouvert_le"] = pd.Timestamp("2016-03-02 10:00", tz="UTC")
    separation = separer(jeu)
    assert separation.apprentissage["ouvert_le"].max() < separation.test["ouvert_le"].min()


def test_separation_refuse_une_part_invalide():
    with pytest.raises(ValueError):
        separer(jeu_fictif(10), part_test=1.5)


def test_jeu_d_apprentissage_lu_dans_la_base(base_migree: Engine):
    lignes = [
        evenement(number="INC1", opened_at="1/3/2016 08:00", resolved_at="1/3/2016 18:00", made_sla="false"),
        evenement(number="INC2", opened_at="2/3/2016 08:00", resolved_at="2/3/2016 09:00", contact_type="Email"),
    ]
    with Session(base_migree) as session, session.begin():
        importer_fichier(session, csv_de(lignes), "essai.csv")
        jeu = charger_jeu(session)
    assert list(jeu.columns) == ["numero", *VARIABLES_AUTORISEES, "sla_depasse"]
    assert jeu["numero"].tolist() == ["INC1", "INC2"]
    assert jeu["sla_depasse"].tolist() == [True, False]
    assert jeu.loc[1, "canal"] == "email" and jeu.loc[0, "priorite"] == "MOYENNE"
