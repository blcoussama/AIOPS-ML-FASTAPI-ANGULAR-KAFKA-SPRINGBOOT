"""Reconstitution d'un ticket à partir de ses événements acceptés (règle 5.3-5) :
les informations connues à l'ouverture viennent du PREMIER événement, le statut, la résolution
et la cible du DERNIER. Lire le dernier événement pour les entrées serait une fuite de données."""

from decimal import Decimal
from typing import Any

from aiops.donnees import nettoyer
from aiops.donnees.controles import lire_date
from aiops.donnees.correspondances import PRIORITES, STATUTS


def ordre_evenement(ligne: dict[str, str]) -> tuple[Any, int]:
    """Ordre chronologique : heure de mise à jour, puis numéro de mise à jour. Le numéro seul n'est pas fiable
    (la source le réutilise pour des événements différents, par exemple INC0000135)."""
    horodatage = lire_date(ligne.get("sys_updated_at", "")) or lire_date(ligne["opened_at"])
    return horodatage, int(ligne["sys_mod_count"])


def reconstituer(evenements: list[dict[str, str]]) -> dict[str, Any]:
    """Rend les colonnes de la table `tickets` (sans `import_id`)."""
    tries = sorted(evenements, key=ordre_evenement)
    premier, dernier = tries[0], tries[-1]
    ouvert_le = lire_date(premier["opened_at"])
    resolu_le = lire_date(dernier.get("resolved_at", ""))
    duree = None
    if ouvert_le is not None and resolu_le is not None:
        duree = Decimal(str(round((resolu_le - ouvert_le).total_seconds() / 60, 2)))
    return {
        "numero": premier["number"].strip(),
        "ouvert_le": ouvert_le,
        "resolu_le": resolu_le,
        "priorite": PRIORITES[premier["priority"]],
        "statut": STATUTS[dernier["incident_state"]],
        "categorie": nettoyer.categorie(premier["category"]),
        "sous_categorie": nettoyer.libelle(premier["subcategory"]),
        "groupe": nettoyer.libelle(premier["assignment_group"]),
        "canal": nettoyer.canal(premier["contact_type"]),
        "valeurs_origine": {
            "priority": premier["priority"],
            "category": premier["category"],
            "subcategory": premier["subcategory"],
            "assignment_group": premier["assignment_group"],
            "contact_type": premier["contact_type"],
            "incident_state": dernier["incident_state"],
            "made_sla": dernier["made_sla"],
        },
        "delai_promis_minutes": None,  # non fourni par le jeu retenu
        "duree_resolution_minutes": duree,
        "duree_aberrante": nettoyer.duree_aberrante(duree),
        # SLA dépassé = made_sla faux au dernier événement (règle 5.2-2, validée le 2/1/2027)
        "sla_depasse": dernier["made_sla"] == "false",
    }
