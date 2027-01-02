"""Import complet dans la base : rapport, lignes brutes, rejets, doublons, tickets reconstitués."""

from pathlib import Path

from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from aiops.bdd import Ticket, TicketBrut
from aiops.donnees.importer import importer_fichier
from tests.test_donnees_controles import csv_de, evenement

EXTRAIT = Path(__file__).resolve().parents[2] / "donnees" / "exemple" / "incident_event_log_extrait.csv"


def test_import_rejette_sans_interrompre_et_ecarte_les_doublons(base_migree: Engine):
    lignes = [
        evenement(number="INC1", sys_mod_count="0"),
        evenement(number="INC1", sys_mod_count="0"),  # doublon de la ligne 1
        evenement(number="INC1", sys_mod_count="1", incident_state="Closed", made_sla="false"),
        evenement(number="INC2", resolved_at="28/2/2016 10:00"),  # résolution avant l'ouverture
        evenement(number="INC3", incident_state="-100"),  # état inconnu
        evenement(number="INC4"),
    ]
    with Session(base_migree) as session, session.begin():
        rapport = importer_fichier(session, csv_de(lignes), "essai.csv", version_jeu="essai")
        compteurs = (rapport.lignes_lues, rapport.lignes_acceptees, rapport.lignes_rejetees, rapport.doublons)
        assert compteurs == (6, 3, 2, 1)
        motifs = dict(session.execute(select(TicketBrut.numero_ligne, TicketBrut.motif_rejet)).all())
        assert motifs == {
            1: None,
            2: "doublon de la ligne 1 (ligne identique)",
            3: None,
            4: "date de résolution avant l'ouverture",
            5: "état inconnu (-100)",
            6: None,
        }
        tickets = {t.numero: t for t in session.scalars(select(Ticket))}
        assert set(tickets) == {"INC1", "INC4"}
        assert tickets["INC1"].sla_depasse is True


def test_ligne_brute_gardee_sans_modification(base_migree: Engine):
    ligne = evenement(number="INC9", category="?")
    with Session(base_migree) as session, session.begin():
        importer_fichier(session, csv_de([ligne]), "essai.csv")
        assert session.scalar(select(TicketBrut.contenu)) == ligne


def test_reimport_du_meme_fichier_ecarte_les_tickets_deja_importes(base_migree: Engine):
    contenu = csv_de([evenement(number="INC1"), evenement(number="INC1", sys_mod_count="1")])
    with Session(base_migree) as session, session.begin():
        importer_fichier(session, contenu, "essai.csv")
        second = importer_fichier(session, contenu, "essai.csv")
        assert (second.lignes_acceptees, second.doublons) == (0, 2)
        assert session.scalar(select(func.count()).select_from(Ticket)) == 1


def test_import_de_l_extrait_versionne(base_migree: Engine):
    with Session(base_migree) as session, session.begin():
        rapport = importer_fichier(session, EXTRAIT.read_bytes(), EXTRAIT.name, version_jeu="uci-498")
        assert rapport.lignes_lues == 1758
        assert rapport.lignes_acceptees + rapport.lignes_rejetees + rapport.doublons == 1758
        assert session.scalar(select(func.count()).select_from(Ticket)) == 300
        assert session.scalar(select(func.count()).select_from(TicketBrut)) == 1758


def test_meme_numero_de_mise_a_jour_mais_evenements_differents_acceptes(base_migree: Engine):
    """Anomalie réelle de la source (INC0000135) : deux événements différents portent le même sys_mod_count."""
    lignes = [
        evenement(number="INC135", sys_mod_count="7", incident_state="Active", sys_updated_at="29/2/2016 09:27"),
        evenement(number="INC135", sys_mod_count="6", incident_state="Resolved", sys_updated_at="29/2/2016 16:17"),
        evenement(number="INC135", sys_mod_count="7", incident_state="Closed", sys_updated_at="5/3/2016 17:00"),
    ]
    with Session(base_migree) as session, session.begin():
        rapport = importer_fichier(session, csv_de(lignes), "essai.csv")
        assert (rapport.lignes_acceptees, rapport.doublons) == (3, 0)
        assert session.scalar(select(Ticket.statut)) == "FERME"
