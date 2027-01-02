"""Contrôle des lignes, lecture des fichiers et reconstitution des tickets (sans base de données)."""

import json
from datetime import UTC, datetime

import pytest

from aiops.bdd.enumerations import Priorite, Statut
from aiops.commun.erreurs import ErreurMetier
from aiops.donnees import lecture
from aiops.donnees.controles import controler
from aiops.donnees.lecture import COLONNES_OBLIGATOIRES, lire
from aiops.donnees.reconstitution import reconstituer


def evenement(**valeurs) -> dict[str, str]:
    ligne = {
        "number": "INC0001",
        "incident_state": "New",
        "sys_mod_count": "0",
        "made_sla": "true",
        "opened_at": "29/2/2016 01:16",
        "sys_updated_at": "29/2/2016 01:23",
        "contact_type": "Phone",
        "category": "Category 55",
        "subcategory": "Subcategory 170",
        "priority": "3 - Moderate",
        "assignment_group": "Group 56",
        "resolved_at": "29/2/2016 11:29",
    }
    return ligne | valeurs


def test_ligne_valide_acceptee():
    assert controler(evenement()) is None


@pytest.mark.parametrize(
    ("valeurs", "motif"),
    [
        ({"number": ""}, "identifiant du ticket absent"),
        ({"number": "?"}, "identifiant du ticket absent"),
        ({"opened_at": "?"}, "date d'ouverture absente ou invalide"),
        ({"opened_at": "2016-02-29"}, "date d'ouverture absente ou invalide"),
        ({"resolved_at": "28/2/2016 10:00"}, "date de résolution avant l'ouverture"),
        ({"resolved_at": "hier"}, "date de résolution invalide"),
        ({"sys_mod_count": "x"}, "numéro de mise à jour (sys_mod_count) absent ou invalide"),
        ({"incident_state": "-100"}, "état inconnu (-100)"),
        ({"priority": "5 - Planning"}, "priorité inconnue (5 - Planning)"),
        ({"made_sla": "?"}, "respect du SLA inconnu (?)"),
    ],
)
def test_ligne_invalide_rejetee_avec_son_motif(valeurs, motif):
    assert controler(evenement(**valeurs)) == motif


def test_resolution_absente_acceptee():
    assert controler(evenement(resolved_at="?")) is None


def test_reconstitution_valeurs_d_ouverture_au_premier_evenement():
    premier = evenement(sys_mod_count="0", assignment_group="Group 56", category="Category 55")
    dernier = evenement(
        sys_mod_count="4",
        assignment_group="Group 70",
        category="Category 9",
        incident_state="Closed",
        made_sla="false",
        sys_updated_at="5/3/2016 12:00",
    )
    ticket = reconstituer([dernier, premier])
    assert ticket["groupe"] == "Group 56"
    assert ticket["categorie"] == "Category 55"
    assert ticket["statut"] == Statut.FERME
    assert ticket["sla_depasse"] is True
    assert ticket["priorite"] == Priorite.MOYENNE
    assert ticket["ouvert_le"] == datetime(2016, 2, 29, 1, 16, tzinfo=UTC)
    assert float(ticket["duree_resolution_minutes"]) == 613.0
    assert ticket["delai_promis_minutes"] is None
    assert ticket["valeurs_origine"]["priority"] == "3 - Moderate"


def test_reconstitution_sla_respecte_et_valeurs_manquantes():
    ticket = reconstituer([evenement(made_sla="true", category="?", subcategory="?", resolved_at="?")])
    assert ticket["sla_depasse"] is False
    assert ticket["categorie"] == "inconnue"
    assert ticket["sous_categorie"] is None
    assert ticket["resolu_le"] is None and ticket["duree_resolution_minutes"] is None


def csv_de(lignes: list[dict[str, str]], colonnes=COLONNES_OBLIGATOIRES) -> bytes:
    entete = ",".join(colonnes)
    corps = "\n".join(",".join(ligne.get(c, "") for c in colonnes) for ligne in lignes)
    return f"{entete}\n{corps}\n".encode()


def test_lecture_csv_et_json_identiques():
    lignes = [evenement(), evenement(sys_mod_count="1")]
    depuis_csv = lire(csv_de(lignes), "journal.csv")
    depuis_json = lire(json.dumps(lignes).encode(), "journal.json")
    assert depuis_csv == depuis_json == lignes


def test_colonne_obligatoire_manquante_refusee():
    colonnes = [c for c in COLONNES_OBLIGATOIRES if c != "made_sla"]
    with pytest.raises(ErreurMetier) as erreur:
        lire(csv_de([evenement()], colonnes), "journal.csv")
    assert erreur.value.code == "COLONNE_MANQUANTE" and erreur.value.details == {"colonnes": ["made_sla"]}


def test_format_non_supporte_refuse():
    with pytest.raises(ErreurMetier, match="CSV et JSON") as erreur:
        lire(b"x", "journal.xlsx")
    assert erreur.value.status == 422


def test_fichier_trop_gros_refuse(monkeypatch):
    monkeypatch.setattr(lecture, "TAILLE_MAX_OCTETS", 10)
    with pytest.raises(ErreurMetier) as erreur:
        lire(csv_de([evenement()]), "journal.csv")
    assert erreur.value.status == 413 and erreur.value.code == "FICHIER_TROP_GROS"
