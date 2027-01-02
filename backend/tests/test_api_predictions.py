"""API : santé, prédiction, enregistrement, erreurs, Swagger (AP-01 à AP-03, AP-07, AP-08)."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from aiops.bdd import Prediction
from tests.api_outils import client, client_avec_modele  # noqa: F401  (fixtures)
from tests.test_modele_entrainement import base_avec_extrait, dossier_artefacts  # noqa: F401  (fixtures)

TICKET = {
    "numero": "INC-10025",
    "priorite": "HAUTE",
    "categorie": "Category 26",
    "groupe": "Group 70",
    "canal": "telephone",
    "ouvert_le": "2026-12-28T09:10:00Z",
}


def format_erreur(corps: dict) -> bool:
    return {"status", "code", "message", "horodatage"} <= set(corps)


def test_sante_sans_modele_en_service(client):  # noqa: F811
    attendu = {"statut": "DEGRADE", "api": "OK", "base": "OK", "modele_en_service": None}
    assert client.get("/api/sante").json() == attendu


def test_prediction_refusee_sans_modele_en_service(client):  # noqa: F811
    reponse = client.post("/api/predictions", json=TICKET)
    assert reponse.status_code == 503
    assert reponse.json()["code"] == "AUCUN_MODELE_EN_SERVICE" and format_erreur(reponse.json())


def test_champ_posterieur_a_l_ouverture_refuse(client):  # noqa: F811
    reponse = client.post("/api/predictions", json=TICKET | {"resolu_le": "2026-12-28T12:00:00Z"})
    assert reponse.status_code == 422
    assert reponse.json()["code"] == "CHAMP_INTERDIT" and reponse.json()["details"] == {"champs": ["resolu_le"]}


def test_requete_invalide(client):  # noqa: F811
    for corps in (TICKET | {"priorite": "URGENTE"}, TICKET | {"couleur": "bleu"}, {"priorite": "HAUTE"}):
        reponse = client.post("/api/predictions", json=corps)
        assert reponse.status_code == 422 and reponse.json()["code"] == "REQUETE_INVALIDE"


def test_prediction_rendue_et_enregistree(client_avec_modele, base_avec_extrait):  # noqa: F811
    reponse = client_avec_modele.post("/api/predictions", json=TICKET)
    assert reponse.status_code == 200
    corps = reponse.json()
    assert 0 <= corps["probabilite"] <= 1
    assert corps["classe_risque"] in {"FAIBLE", "MOYEN", "ELEVE"}
    assert corps["version_modele"] == "rf-v1"
    assert corps["avertissement"] == "Aide à la décision, pas une garantie."
    assert len(corps["facteurs"]) == 3
    with Session(base_avec_extrait) as session:
        ligne = session.scalar(select(Prediction))
        assert session.scalar(select(func.count()).select_from(Prediction)) == 1
        assert (ligne.numero_ticket, ligne.version_modele, ligne.origine.value) == ("INC-10025", "rf-v1", "DEMANDE")
        assert ligne.entrees["groupe"] == "Group 70"
    dernieres = client_avec_modele.get("/api/predictions", params={"origine": "DEMANDE"}).json()
    assert [p["numero"] for p in dernieres] == ["INC-10025"]
    assert client_avec_modele.get("/api/sante").json()["statut"] == "OK"


def test_tickets_a_risque_du_plus_au_moins_menace(client_avec_modele):  # noqa: F811
    for numero, priorite in (("INC-A", "CRITIQUE"), ("INC-B", "HAUTE"), ("INC-C", "BASSE")):
        client_avec_modele.post("/api/predictions", json=TICKET | {"numero": numero, "priorite": priorite})
    page = client_avec_modele.get("/api/predictions/a-risque").json()
    probabilites = [p["probabilite"] for p in page["elements"]]
    assert probabilites == sorted(probabilites, reverse=True)
    assert all(p["classe_risque"] == "ELEVE" for p in page["elements"])
    assert page["total"] == len(page["elements"]) and page["page"] == 1


def test_documentation_et_route_inconnue(client):  # noqa: F811
    assert client.get("/docs").status_code == 200
    assert "/api/predictions" in client.get("/openapi.json").json()["paths"]
    reponse = client.get("/api/inconnue")
    assert reponse.status_code == 404 and format_erreur(reponse.json())
