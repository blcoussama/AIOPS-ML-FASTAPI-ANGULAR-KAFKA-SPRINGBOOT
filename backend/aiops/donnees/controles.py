"""Contrôle d'une ligne du journal (règles 5.1-1 et 5.1-2) : rend le motif du rejet, ou None si elle est acceptée."""

from datetime import UTC, datetime

from aiops.donnees.correspondances import INCONNU, PRIORITES, STATUTS

FORMAT_DATE = "%d/%m/%Y %H:%M"


def lire_date(texte: str) -> datetime | None:
    """Date de la source (`JJ/MM/AAAA HH:MM`, sans fuseau : traitée comme UTC). None si absente ou illisible."""
    texte = (texte or "").strip()
    if not texte or texte == INCONNU:
        return None
    try:
        return datetime.strptime(texte, FORMAT_DATE).replace(tzinfo=UTC)
    except ValueError:
        return None


def date_presente(texte: str) -> bool:
    texte = (texte or "").strip()
    return bool(texte) and texte != INCONNU


def controler(ligne: dict[str, str]) -> str | None:
    numero = (ligne.get("number") or "").strip()
    if not numero or numero == INCONNU:
        return "identifiant du ticket absent"
    if not (ligne.get("sys_mod_count") or "").strip().isdigit():
        return "numéro de mise à jour (sys_mod_count) absent ou invalide"
    ouverture = lire_date(ligne.get("opened_at", ""))
    if ouverture is None:
        return "date d'ouverture absente ou invalide"
    resolution = lire_date(ligne.get("resolved_at", ""))
    if date_presente(ligne.get("resolved_at", "")) and resolution is None:
        return "date de résolution invalide"
    if resolution is not None and resolution < ouverture:
        return "date de résolution avant l'ouverture"
    if ligne.get("incident_state") not in STATUTS:
        return f"état inconnu ({ligne.get('incident_state')})"
    if ligne.get("priority") not in PRIORITES:
        return f"priorité inconnue ({ligne.get('priority')})"
    if ligne.get("made_sla") not in ("true", "false"):
        return f"respect du SLA inconnu ({ligne.get('made_sla')})"
    return None
