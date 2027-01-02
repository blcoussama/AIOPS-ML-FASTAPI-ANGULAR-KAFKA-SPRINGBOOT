"""Comptes fictifs de démonstration, un par rôle. Leurs mots de passe viennent des variables d'environnement
AIOPS_MDP_<ROLE> ; la base ne garde que l'empreinte bcrypt. Un rôle sans mot de passe défini n'a pas de compte."""

import os

import bcrypt

COMPTES_DEMO = {
    "agent": ("AGENT", "AIOPS_MDP_AGENT"),
    "responsable": ("RESPONSABLE", "AIOPS_MDP_RESPONSABLE"),
    "data-scientist": ("DATA_SCIENTIST", "AIOPS_MDP_DATA_SCIENTIST"),
    "admin": ("ADMIN", "AIOPS_MDP_ADMIN"),
}


def empreinte(mot_de_passe: str) -> str:
    return bcrypt.hashpw(mot_de_passe.encode(), bcrypt.gensalt()).decode()


def verifier(mot_de_passe: str, empreinte_enregistree: str) -> bool:
    try:
        return bcrypt.checkpw(mot_de_passe.encode(), empreinte_enregistree.encode())
    except ValueError:
        return False


def comptes_a_creer() -> list[dict[str, str]]:
    """Identifiant, rôle et empreinte des comptes dont le mot de passe est défini."""
    comptes = []
    for identifiant, (role, variable) in COMPTES_DEMO.items():
        mot_de_passe = os.environ.get(variable)
        if mot_de_passe:
            comptes.append({"identifiant": identifiant, "role": role, "mot_de_passe": empreinte(mot_de_passe)})
    return comptes
