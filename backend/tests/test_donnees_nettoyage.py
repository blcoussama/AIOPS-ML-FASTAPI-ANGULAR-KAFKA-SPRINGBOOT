"""Normalisation, valeurs manquantes et durées aberrantes (règles 5.1-5 à 5.1-7)."""

from decimal import Decimal

import pytest

from aiops.donnees import nettoyer
from aiops.donnees.reconstitution import reconstituer
from tests.test_donnees_controles import evenement


@pytest.mark.parametrize(
    ("source", "attendu"),
    [
        ("Phone", "telephone"),
        ("Self service", "libre_service"),
        ("IVR", "serveur_vocal"),
        ("Direct opening", "ouverture_directe"),
        ("Email", "email"),
        ("  Chat  Web ", "chat_web"),
        ("?", None),
        ("", None),
    ],
)
def test_canal_ramene_a_une_valeur_connue(source, attendu):
    assert nettoyer.canal(source) == attendu


def test_libelle_sans_espaces_superflus_et_manquant_vide():
    assert nettoyer.libelle("  Group   56 ") == "Group 56"
    assert nettoyer.libelle("?") is None


def test_categorie_manquante_explicite():
    assert nettoyer.categorie("?") == "inconnue"
    assert nettoyer.categorie("Category 55") == "Category 55"


@pytest.mark.parametrize(
    ("minutes", "aberrante"),
    [(None, False), (Decimal("0"), False), (Decimal("129600"), False), (Decimal("129600.01"), True)],
)
def test_duree_aberrante_au_dela_de_90_jours(minutes, aberrante):
    assert nettoyer.duree_aberrante(minutes) is aberrante


def test_reconstitution_normalise_et_garde_la_valeur_d_origine():
    ticket = reconstituer([evenement(contact_type="Self service", assignment_group=" Group 56 ")])
    assert ticket["canal"] == "libre_service"
    assert ticket["groupe"] == "Group 56"
    assert ticket["valeurs_origine"]["contact_type"] == "Self service"
    assert ticket["valeurs_origine"]["assignment_group"] == " Group 56 "


def test_reconstitution_signale_une_duree_aberrante_sans_la_modifier():
    ticket = reconstituer([evenement(opened_at="1/1/2016 00:00", resolved_at="1/5/2016 00:00")])
    assert ticket["duree_aberrante"] is True
    assert float(ticket["duree_resolution_minutes"]) == 121 * 24 * 60


def test_toutes_les_regles_de_valeurs_manquantes_sont_ecrites():
    assert set(nettoyer.REGLES_VALEURS_MANQUANTES) == {
        "categorie",
        "sous_categorie",
        "groupe",
        "canal",
        "resolu_le",
        "sla_depasse",
    }
