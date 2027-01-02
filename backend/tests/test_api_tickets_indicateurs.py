"""API : tickets et indicateurs (AP-04, AP-05), chaque indicateur recoupé par une requête SQL de contrôle."""

import pytest
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from aiops.donnees.importer import importer_fichier
from tests.api_outils import client_pour
from tests.test_donnees_controles import csv_de, evenement

LIGNES = [
    # ouvert le 1/3 : résolu en 10 h, SLA dépassé
    evenement(
        number="INC1",
        opened_at="1/3/2016 08:00",
        resolved_at="1/3/2016 18:00",
        made_sla="false",
        incident_state="Closed",
        priority="1 - Critical",
    ),
    # ouvert le 2/3 : résolu en 2 h, SLA respecté
    evenement(number="INC2", opened_at="2/3/2016 08:00", resolved_at="2/3/2016 10:00", incident_state="Closed"),
    # ouvert le 2/3 : encore en cours
    evenement(
        number="INC3", opened_at="2/3/2016 09:00", resolved_at="?", incident_state="Active", category="Category 9"
    ),
    # ouvert le 3/3 : durée aberrante (plus de 90 jours), SLA dépassé
    evenement(
        number="INC4",
        opened_at="3/3/2016 08:00",
        resolved_at="15/6/2016 08:00",
        made_sla="false",
        incident_state="Closed",
    ),
    # ouvert le 4/3 : annulé
    evenement(number="INC5", opened_at="4/3/2016 08:00", resolved_at="4/3/2016 09:00", incident_state="Canceled"),
]


@pytest.fixture
def client_tickets(base_migree: Engine):
    with Session(base_migree) as session, session.begin():
        importer_fichier(session, csv_de(LIGNES), "essai.csv")
    return client_pour(base_migree), base_migree


def sql(moteur: Engine, requete: str):
    with moteur.connect() as connexion:
        return connexion.execute(text(requete)).scalar()


def test_indicateurs_conformes_aux_definitions(client_tickets):
    client, moteur = client_tickets
    indicateurs = client.get("/api/indicateurs").json()
    assert indicateurs["volume"] == sql(moteur, "SELECT count(*) FROM tickets WHERE statut <> 'ANNULE'") == 4
    assert (
        indicateurs["backlog"]
        == sql(moteur, "SELECT count(*) FROM tickets WHERE statut IN ('NOUVEAU','EN_COURS','EN_ATTENTE')")
        == 1
    )
    # Délai : résolus, non annulés, durées aberrantes exclues → INC1 (10 h) et INC2 (2 h)
    assert indicateurs["delai_resolution_heures"] == {"mediane": 6.0, "moyenne": 6.0}
    # Respect : résolus non annulés dont le respect est connu → INC1 (dépassé), INC2 (respecté), INC4 (dépassé)
    controle = sql(
        moteur,
        "SELECT round(100.0 * sum(CASE WHEN NOT sla_depasse THEN 1 ELSE 0 END) / count(*), 1) FROM tickets "
        "WHERE statut <> 'ANNULE' AND resolu_le IS NOT NULL AND sla_depasse IS NOT NULL",
    )
    assert indicateurs["taux_respect_sla"] == float(controle) == 33.3
    assert indicateurs["taux_depassement"] == 66.7
    assert (indicateurs["tickets_dans_delai"], indicateurs["tickets_hors_delai"]) == (1, 2)
    assert indicateurs["repartitions"]["priorite"] == {"MOYENNE": 3, "CRITIQUE": 1}
    assert [jour["volume"] for jour in indicateurs["evolution"]] == [1, 2, 1]


def test_filtres_appliques_et_rappeles(client_tickets):
    client, _ = client_tickets
    indicateurs = client.get(
        "/api/indicateurs", params={"debut": "2016-03-02", "fin": "2016-03-02", "priorite": ["MOYENNE"]}
    ).json()
    assert indicateurs["filtres"]["debut"] == "2016-03-02" and indicateurs["filtres"]["priorite"] == ["MOYENNE"]
    assert indicateurs["volume"] == 2 and indicateurs["backlog"] == 1


def test_liste_des_tickets_filtree_et_paginee(client_tickets):
    client, _ = client_tickets
    page = client.get("/api/tickets", params={"taille": 2}).json()
    assert page["total"] == 5 and page["taille"] == 2 and len(page["elements"]) == 2
    assert [t["numero"] for t in page["elements"]] == ["INC5", "INC4"]  # du plus récent au plus ancien
    suite = client.get("/api/tickets", params={"taille": 2, "page": 3}).json()
    assert [t["numero"] for t in suite["elements"]] == ["INC1"]
    filtres = client.get("/api/tickets", params={"statut": ["EN_COURS"], "categorie": ["Category 9"]}).json()
    assert [t["numero"] for t in filtres["elements"]] == ["INC3"]
    assert filtres["elements"][0]["sla_depasse"] is False and filtres["elements"][0]["canal"] == "telephone"


def test_filtre_invalide_refuse(client_tickets):
    client, _ = client_tickets
    reponse = client.get("/api/tickets", params={"priorite": "URGENTE"})
    assert reponse.status_code == 422 and reponse.json()["code"] == "REQUETE_INVALIDE"
