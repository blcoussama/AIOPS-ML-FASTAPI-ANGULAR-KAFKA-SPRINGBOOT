"""Variables d'entrée du modèle (règle 5.3) : uniquement ce qui est connu à l'ouverture d'un ticket.

La liste est enregistrée avec chaque version du modèle (5.3-4). L'heure et le jour d'ouverture sont
calculés DANS le pipeline à partir de `ouvert_le` (aiops.modele.preparation), jamais à côté.
"""

from collections.abc import Iterable

from aiops.commun.erreurs import ErreurMetier

# Colonnes de la table `tickets` connues à l'ouverture, lues sur le premier événement du ticket
VARIABLES_CATEGORIELLES = ("priorite", "categorie", "sous_categorie", "groupe", "canal")
VARIABLE_DATE = "ouvert_le"
VARIABLES_AUTORISEES = (*VARIABLES_CATEGORIELLES, VARIABLE_DATE)

# Champs postérieurs à l'ouverture : jamais en entrée (5.3-2)
CHAMPS_INTERDITS = frozenset(
    {
        "resolu_le",
        "duree_resolution_minutes",
        "duree_aberrante",
        "statut",
        "sla_depasse",
        "made_sla",
        "delai_promis_minutes",
        "reassignment_count",
        "reopen_count",
        "sys_mod_count",
        "closed_at",
        "resolved_at",
        "nombre_reaffectations",
    }
)

CIBLE = "sla_depasse"


def verifier_variables(colonnes: Iterable[str]) -> None:
    """Refuse toute liste de variables qui contient un champ interdit ou inconnu."""
    colonnes = list(colonnes)
    interdites = sorted(set(colonnes) & CHAMPS_INTERDITS)
    if interdites:
        raise ErreurMetier(
            422,
            "CHAMP_INTERDIT",
            f"Champ(s) non connu(s) à l'ouverture d'un ticket : {', '.join(interdites)}.",
            {"champs": interdites},
        )
    inconnues = sorted(set(colonnes) - set(VARIABLES_AUTORISEES))
    if inconnues:
        raise ErreurMetier(422, "REQUETE_INVALIDE", f"Variable(s) inconnue(s) : {', '.join(inconnues)}.")
