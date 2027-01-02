"""API : modèles, paramètres, imports et qualité (AP-06, DO-02, DO-03, DO-08)."""

from tests.api_outils import client, client_avec_modele, connecter  # noqa: F401  (fixtures)
from tests.test_donnees_controles import csv_de, evenement
from tests.test_modele_entrainement import base_avec_extrait, dossier_artefacts  # noqa: F401  (fixtures)


def test_modele_en_service_absent(client):  # noqa: F811
    reponse = client.get("/api/modeles/en-service")
    assert reponse.status_code == 503 and reponse.json()["code"] == "AUCUN_MODELE_EN_SERVICE"
    assert client.get("/api/modeles").json() == []


def test_modeles_et_changement_de_modele_en_service(client_avec_modele):  # noqa: F811
    modeles = client_avec_modele.get("/api/modeles").json()
    assert {m["version"] for m in modeles} == {"baseline-v1", "rl-v1", "rf-v1"}
    en_service = client_avec_modele.get("/api/modeles/en-service").json()
    assert en_service["version"] == "rf-v1" and en_service["en_service"] is True
    assert "resolu_le" not in en_service["variables"] and "ouvert_le" in en_service["variables"]
    assert {"precision", "recall", "f1", "matrice_confusion", "tickets_test"} <= set(en_service["metriques"])

    # Choisir le modèle : data scientist seulement
    assert client_avec_modele.patch("/api/modeles/rl-v1/mise-en-service").json()["code"] == "ACCES_REFUSE"
    connecter(client_avec_modele, "data-scientist")
    reponse = client_avec_modele.patch("/api/modeles/rl-v1/mise-en-service")
    assert reponse.status_code == 200 and reponse.json()["en_service"] is True
    assert client_avec_modele.get("/api/modeles/en-service").json()["version"] == "rl-v1"
    assert [m["version"] for m in client_avec_modele.get("/api/modeles").json() if m["en_service"]] == ["rl-v1"]
    # Les seuils du modèle mis en service deviennent les seuils en vigueur
    seuils_rl = reponse.json()["metriques"]["seuils"]
    parametres = {p["cle"]: p["valeur"] for p in client_avec_modele.get("/api/parametres").json()}
    assert float(parametres["seuil_eleve"]) == seuils_rl["seuil_eleve"]

    inconnu = client_avec_modele.patch("/api/modeles/rf-v9/mise-en-service")
    assert inconnu.status_code == 404 and inconnu.json()["code"] == "MODELE_INTROUVABLE"


def test_parametres_valides_et_invalides(client_avec_modele):  # noqa: F811
    parametres = {p["cle"]: p["valeur"] for p in client_avec_modele.get("/api/parametres").json()}
    assert set(parametres) == {"seuil_moyen", "seuil_eleve", "rythme_simulateur_secondes"}
    eleve = float(parametres["seuil_eleve"])

    assert (
        client_avec_modele.put("/api/parametres/rythme_simulateur_secondes", json={"valeur": "5"}).json()["valeur"]
        == "5"
    )
    assert client_avec_modele.put("/api/parametres/seuil_moyen", json={"valeur": str(eleve / 2)}).status_code == 200
    for cle, valeur in (
        ("seuil_moyen", str(min(eleve + 0.01, 0.99))),  # doit rester sous le seuil élevé
        ("seuil_eleve", "1.5"),
        ("seuil_eleve", "abc"),
        ("rythme_simulateur_secondes", "61"),
        ("rythme_simulateur_secondes", "2.5"),
    ):
        reponse = client_avec_modele.put(f"/api/parametres/{cle}", json={"valeur": valeur})
        assert reponse.status_code == 422 and reponse.json()["code"] == "REQUETE_INVALIDE", (cle, valeur)
    assert client_avec_modele.put("/api/parametres/couleur", json={"valeur": "1"}).status_code == 404
    supplementaire = client_avec_modele.put("/api/parametres/seuil_moyen", json={"valeur": "0.2", "autre": 1})
    assert supplementaire.status_code == 422


def test_import_rejets_et_qualite(client):  # noqa: F811
    assert client.get("/api/qualite").json()["code"] == "AUCUN_IMPORT"
    lignes = [
        evenement(number="INC1", opened_at="1/3/2016 08:00", resolved_at="1/3/2016 18:00"),
        evenement(number="INC2", opened_at="2/3/2016 08:00", resolved_at="1/3/2016 10:00"),  # résolu avant l'ouverture
    ]
    reponse = client.post(
        "/api/imports",
        files={"fichier": ("essai.csv", csv_de(lignes), "text/csv")},
        data={"version_jeu": "essai"},
    )
    assert reponse.status_code == 201
    rapport = reponse.json()
    assert (rapport["lignes_lues"], rapport["lignes_acceptees"], rapport["lignes_rejetees"]) == (2, 1, 1)
    assert rapport["version_jeu"] == "essai" and rapport["fichier"] == "essai.csv"

    imports = client.get("/api/imports").json()
    assert imports["total"] == 1 and imports["elements"][0]["id"] == rapport["id"]
    rejets = client.get(f"/api/imports/{rapport['id']}/rejets").json()
    assert rejets["total"] == 1 and rejets["elements"][0]["contenu"]["number"] == "INC2"
    assert rejets["elements"][0]["motif_rejet"]
    assert client.get("/api/imports/999/rejets").json()["code"] == "IMPORT_INTROUVABLE"

    qualite = client.get("/api/qualite").json()
    assert qualite["import_id"] == rapport["id"] and qualite["lignes"] == 1


def test_import_format_refuse(client):  # noqa: F811
    reponse = client.post("/api/imports", files={"fichier": ("essai.txt", b"bonjour", "text/plain")})
    assert reponse.status_code in (415, 422) and reponse.json()["code"] == "FORMAT_NON_SUPPORTE"
