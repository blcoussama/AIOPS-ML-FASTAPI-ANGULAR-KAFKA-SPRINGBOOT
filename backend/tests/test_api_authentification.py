"""Connexion et droits (AP-09) : jeton JWT de 8 heures, rôles du tableau 3.3 vérifiés par l'API."""

from datetime import UTC, datetime, timedelta

import jwt
import pytest
from sqlalchemy import Engine, select, text
from sqlalchemy.orm import Session

from aiops.bdd import Utilisateur
from tests.api_outils import MOTS_DE_PASSE, client_pour, connecter


@pytest.fixture
def anonyme(base_migree: Engine):
    return client_pour(base_migree, identifiant=None)


def test_comptes_de_demonstration_crees_avec_empreinte(base_migree):
    with Session(base_migree) as session:
        comptes = {u.identifiant: u for u in session.scalars(select(Utilisateur))}
    assert {c: comptes[c].role.value for c in comptes} == {
        "agent": "AGENT",
        "responsable": "RESPONSABLE",
        "data-scientist": "DATA_SCIENTIST",
        "admin": "ADMIN",
    }
    assert all(u.mot_de_passe.startswith("$2") and "essai" not in u.mot_de_passe for u in comptes.values())


def test_jeton_valable_8_heures_avec_identifiant_et_role(anonyme):
    reponse = anonyme.post("/api/auth/jeton", json={"identifiant": "agent", "mot_de_passe": MOTS_DE_PASSE["agent"]})
    assert reponse.status_code == 200
    corps = reponse.json()
    assert (corps["type"], corps["identifiant"], corps["role"]) == ("Bearer", "agent", "AGENT")
    duree = datetime.fromisoformat(corps["expire_le"]) - datetime.now(UTC)
    assert timedelta(hours=7, minutes=59) < duree <= timedelta(hours=8)
    contenu = jwt.decode(corps["jeton"], options={"verify_signature": False})
    assert (contenu["sub"], contenu["role"]) == ("agent", "AGENT")


def test_identifiants_invalides(anonyme):
    for corps in ({"identifiant": "agent", "mot_de_passe": "faux"}, {"identifiant": "inconnu", "mot_de_passe": "x"}):
        reponse = anonyme.post("/api/auth/jeton", json=corps)
        assert reponse.status_code == 401 and reponse.json()["code"] == "IDENTIFIANTS_INVALIDES"


def test_sans_jeton_ou_jeton_invalide_non_connecte(anonyme):
    assert anonyme.get("/api/sante").status_code == 200  # route publique
    assert anonyme.get("/api/tickets").json()["code"] == "NON_CONNECTE"
    anonyme.headers["Authorization"] = "Bearer abc"
    assert anonyme.get("/api/tickets").status_code == 401
    expire = jwt.encode(
        {"sub": "admin", "uid": 1, "role": "ADMIN", "exp": datetime.now(UTC) - timedelta(minutes=1)},
        jwt.Key.load("cle-de-test-uniquement-pour-pytest-0123456789", "HS256"),
        algorithm="HS256",
    )
    anonyme.headers["Authorization"] = f"Bearer {expire}"
    assert anonyme.get("/api/tickets").json()["code"] == "NON_CONNECTE"
    falsifie = jwt.encode(
        {"sub": "admin", "uid": 1, "role": "ADMIN", "exp": 9999999999},
        jwt.Key.load("une-autre-cle-de-test-0123456789abcdef", "HS256"),
        algorithm="HS256",
    )
    anonyme.headers["Authorization"] = f"Bearer {falsifie}"
    assert anonyme.get("/api/tickets").json()["code"] == "NON_CONNECTE"


# Tableau 3.3 : (méthode, route, corps) → comptes autorisés
DROITS = [
    ("get", "/api/tickets", None, {"agent", "responsable", "data-scientist", "admin"}),
    ("get", "/api/indicateurs", None, {"agent", "responsable", "data-scientist", "admin"}),
    ("get", "/api/predictions", None, {"agent", "responsable", "data-scientist", "admin"}),
    ("get", "/api/modeles", None, {"agent", "responsable", "data-scientist", "admin"}),
    ("get", "/api/imports", None, {"data-scientist", "admin"}),
    ("get", "/api/parametres", None, {"responsable", "data-scientist", "admin"}),
    ("put", "/api/parametres/rythme_simulateur_secondes", {"valeur": "3"}, {"admin"}),
    ("patch", "/api/modeles/rf-v9/mise-en-service", None, {"data-scientist"}),  # 404 une fois autorisé
]


@pytest.mark.parametrize("identifiant", list(MOTS_DE_PASSE))
def test_droits_selon_le_role(base_migree, identifiant):
    client = client_pour(base_migree, identifiant)
    for methode, route, corps, autorises in DROITS:
        reponse = client.request(methode.upper(), route, json=corps)
        if identifiant in autorises:
            assert reponse.status_code != 403, (identifiant, route)
        else:
            assert reponse.status_code == 403 and reponse.json()["code"] == "ACCES_REFUSE", (identifiant, route)


def test_auteur_enregistre(base_migree):
    client = connecter(client_pour(base_migree, identifiant=None), "admin")
    client.put("/api/parametres/rythme_simulateur_secondes", json={"valeur": "4"})
    parametre = {p["cle"]: p for p in client.get("/api/parametres").json()}["rythme_simulateur_secondes"]
    assert (parametre["valeur"], parametre["modifie_par"]) == ("4", "admin")
    with base_migree.connect() as connexion:
        assert connexion.execute(text("SELECT count(*) FROM utilisateurs")).scalar() == 4
