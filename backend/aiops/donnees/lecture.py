"""Lecture d'un fichier importé (CSV ou JSON) au format du journal d'événements retenu (donnees/README.md)."""

import csv
import io
import json
from pathlib import PurePath

from aiops.commun.erreurs import ErreurMetier

TAILLE_MAX_OCTETS = 50 * 1024 * 1024  # 50 Mo (cahier des charges, 5.8)

# Colonnes sans lesquelles un ticket ne peut pas être reconstitué : le fichier entier est refusé si l'une manque
COLONNES_OBLIGATOIRES = (
    "number",
    "incident_state",
    "sys_mod_count",
    "made_sla",
    "opened_at",
    "sys_updated_at",
    "contact_type",
    "category",
    "subcategory",
    "priority",
    "assignment_group",
    "resolved_at",
)


def lire(contenu: bytes, nom_fichier: str) -> list[dict[str, str]]:
    """Rend les lignes du fichier, dans l'ordre, chacune sous forme de dictionnaire de textes."""
    if len(contenu) > TAILLE_MAX_OCTETS:
        raise ErreurMetier(413, "FICHIER_TROP_GROS", "Le fichier dépasse 50 Mo.", {"octets": len(contenu)})
    extension = PurePath(nom_fichier).suffix.lower()
    if extension == ".csv":
        lignes, colonnes = _lire_csv(contenu)
    elif extension == ".json":
        lignes, colonnes = _lire_json(contenu)
    else:
        raise ErreurMetier(422, "FORMAT_NON_SUPPORTE", "Seuls les fichiers CSV et JSON sont acceptés.")
    manquantes = [c for c in COLONNES_OBLIGATOIRES if c not in colonnes]
    if manquantes:
        raise ErreurMetier(
            422,
            "COLONNE_MANQUANTE",
            f"Colonne(s) obligatoire(s) absente(s) : {', '.join(manquantes)}.",
            {"colonnes": manquantes},
        )
    return lignes


def _texte(contenu: bytes) -> str:
    try:
        return contenu.decode("utf-8-sig")
    except UnicodeDecodeError as erreur:
        raise ErreurMetier(422, "REQUETE_INVALIDE", "Le fichier n'est pas encodé en UTF-8.") from erreur


def _lire_csv(contenu: bytes) -> tuple[list[dict[str, str]], list[str]]:
    lecteur = csv.DictReader(io.StringIO(_texte(contenu)))
    lignes = [{cle: (valeur or "") for cle, valeur in ligne.items() if cle is not None} for ligne in lecteur]
    return lignes, list(lecteur.fieldnames or [])


def _lire_json(contenu: bytes) -> tuple[list[dict[str, str]], list[str]]:
    try:
        donnees = json.loads(_texte(contenu))
    except json.JSONDecodeError as erreur:
        raise ErreurMetier(422, "REQUETE_INVALIDE", "Le fichier JSON est illisible.") from erreur
    if not isinstance(donnees, list) or not all(isinstance(ligne, dict) for ligne in donnees):
        raise ErreurMetier(422, "REQUETE_INVALIDE", "Le fichier JSON doit être une liste d'objets.")
    lignes = [{cle: "" if valeur is None else str(valeur) for cle, valeur in ligne.items()} for ligne in donnees]
    colonnes = sorted({cle for ligne in lignes for cle in ligne}) if lignes else []
    return lignes, colonnes
