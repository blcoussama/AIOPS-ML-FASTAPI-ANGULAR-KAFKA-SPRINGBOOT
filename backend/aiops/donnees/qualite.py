"""Rapport de qualité d'un import (DO-08), au format `RapportQualite` du contrat de l'API.

Les valeurs manquantes sont comptées avant correction (règle 5.1-6) : une catégorie enregistrée
« inconnue » compte comme manquante.

Commande : python -m aiops.donnees.qualite [--import <n°>]   (par défaut : le dernier import)
"""

import argparse
import json
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from aiops.bdd import Import, Ticket
from aiops.commun.erreurs import ErreurMetier
from aiops.donnees.nettoyer import CATEGORIE_INCONNUE

COLONNES_COMPLETUDE = ("categorie", "sous_categorie", "groupe", "canal", "resolu_le", "sla_depasse")
COLONNES_DISTINCTES = ("priorite", "statut", "categorie", "sous_categorie", "groupe", "canal")
COLONNES_REPARTITION = ("priorite", "statut", "canal", "categorie")


def rapport_qualite(session: Session, import_id: int | None = None) -> dict[str, Any]:
    if import_id is None:
        import_id = session.scalar(select(func.max(Import.id)))
        if import_id is None:
            raise ErreurMetier(404, "AUCUN_IMPORT", "Aucun import n'a encore été fait.")
    rapport_import = session.get(Import, import_id)
    if rapport_import is None:
        raise ErreurMetier(404, "IMPORT_INTROUVABLE", f"L'import n° {import_id} n'existe pas.")

    du_import = Ticket.import_id == import_id
    total = session.scalar(select(func.count()).select_from(Ticket).where(du_import)) or 0

    def pourcentage(nombre: int) -> float:
        return round(nombre / total * 100, 1) if total else 0.0

    completude = {}
    for nom in COLONNES_COMPLETUDE:
        colonne = getattr(Ticket, nom)
        renseignees = colonne.is_not(None)
        if nom == "categorie":
            renseignees = colonne != CATEGORIE_INCONNUE
        completude[nom] = pourcentage(session.scalar(select(func.count()).where(du_import, renseignees)) or 0)

    valeurs_distinctes = {
        nom: session.scalar(select(func.count(func.distinct(getattr(Ticket, nom)))).where(du_import)) or 0
        for nom in COLONNES_DISTINCTES
    }

    repartitions = {}
    for nom in COLONNES_REPARTITION:
        colonne = getattr(Ticket, nom)
        lignes = session.execute(
            select(colonne, func.count()).where(du_import).group_by(colonne).order_by(func.count().desc())
        )
        repartitions[nom] = {str(valeur) if valeur is not None else "manquant": n for valeur, n in lignes}

    avec_cible = session.scalar(select(func.count()).where(du_import, Ticket.sla_depasse.is_not(None))) or 0
    depasses = session.scalar(select(func.count()).where(du_import, Ticket.sla_depasse.is_(True))) or 0
    aberrantes = session.scalar(select(func.count()).where(du_import, Ticket.duree_aberrante.is_(True))) or 0

    return {
        "import_id": import_id,
        "lignes": total,
        "completude": completude,
        "doublons": rapport_import.doublons,
        "valeurs_distinctes": valeurs_distinctes,
        "repartitions": repartitions,
        "cible": {
            "tickets_avec_cible": avec_cible,
            "taux_depassement": round(depasses / avec_cible * 100, 1) if avec_cible else None,
        },
        "durees_aberrantes": aberrantes,
        "jeu_simule": False,
    }


def main() -> None:
    from aiops.commun.base_de_donnees import fabrique_sessions

    parametres = argparse.ArgumentParser(description="Affiche le rapport de qualité d'un import.")
    parametres.add_argument("--import", dest="import_id", type=int, default=None)
    arguments = parametres.parse_args()
    with fabrique_sessions()() as session:
        print(json.dumps(rapport_qualite(session, arguments.import_id), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
