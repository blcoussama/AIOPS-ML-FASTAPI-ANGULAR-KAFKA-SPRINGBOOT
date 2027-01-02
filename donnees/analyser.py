"""Analyse du jeu d'incidents et création de l'extrait versionné.

Le fichier source est un journal d'événements : une ligne par mise à jour d'un incident.
Règle appliquée partout dans la plateforme :
  - les informations connues à l'ouverture sont lues sur le PREMIER événement de l'incident ;
  - la cible (SLA dépassé = made_sla faux) est lue sur le DERNIER événement.

Usage, depuis la racine du dépôt (Python 3.12 et pandas) :
  python donnees/analyser.py                 # affiche les chiffres de donnees/README.md
  python donnees/analyser.py --exemple       # écrit aussi donnees/exemple/incident_event_log_extrait.csv
"""

import argparse
from pathlib import Path

import pandas as pd

DOSSIER = Path(__file__).resolve().parent
SOURCE = DOSSIER / "brutes" / "incident_event_log.csv"
EXTRAIT = DOSSIER / "exemple" / "incident_event_log_extrait.csv"
FORMAT_DATE = "%d/%m/%Y %H:%M"
GRAINE = 42
INCIDENTS_EXTRAIT = 300


def charger() -> pd.DataFrame:
    journal = pd.read_csv(SOURCE, na_values=["?"], dtype=str, keep_default_na=False)
    journal["sys_mod_count"] = journal["sys_mod_count"].astype(int)
    for colonne in ("opened_at", "resolved_at", "closed_at", "sys_updated_at"):
        journal[f"{colonne}_date"] = pd.to_datetime(journal[colonne], format=FORMAT_DATE, errors="coerce")
    # Ordre chronologique : heure de mise à jour, puis numéro de mise à jour (le numéro seul n'est pas fiable)
    return journal.sort_values(["number", "sys_updated_at_date", "sys_mod_count"], kind="stable")


def analyser(journal: pd.DataFrame) -> None:
    premier = journal.groupby("number").head(1).set_index("number")
    dernier = journal.groupby("number").tail(1).set_index("number")

    print(f"Événements : {len(journal)} ; incidents : {len(dernier)} ; colonnes : {journal.shape[1] - 4}")
    print(f"Ouverture : du {dernier.opened_at_date.min()} au {dernier.opened_at_date.max()}")
    print(f"État final : {dernier.incident_state.value_counts().to_dict()}")

    cible = dernier.made_sla.map({"true": False, "false": True})
    print(f"Cible connue : {cible.notna().sum()} incidents ; SLA dépassé : {cible.sum()} ({cible.mean() * 100:.1f} %)")
    print(f"made_sla au premier événement : {premier.made_sla.value_counts().to_dict()} "
          "(il bascule à faux pendant la vie du ticket : champ postérieur, cible seulement)")
    print(f"Sans date de résolution : {dernier.resolved_at_date.isna().sum()} ; "
          f"résolution avant ouverture : {(dernier.resolved_at_date < dernier.opened_at_date).sum()}")
    print(f"Premier état enregistré : {premier.incident_state.value_counts().to_dict()}")

    print("\nRépartition par priorité (dernier événement) et taux de dépassement :")
    table = pd.DataFrame({"priorite": dernier.priority, "depasse": cible})
    print(table.groupby("priorite").depasse.agg(tickets="size", taux_depassement=lambda s: round(s.mean() * 100, 1)))

    duree_h = (dernier.resolved_at_date - dernier.opened_at_date).dt.total_seconds() / 3600
    print("\nDurée de résolution (h) par priorité et résultat, médiane :")
    print(pd.DataFrame({"priorite": dernier.priority, "depasse": cible, "duree_h": duree_h})
          .groupby(["priorite", "depasse"]).duree_h.median().round(1))

    print("\nValeurs distinctes et valeurs manquantes (%) au premier événement :")
    for colonne in ("priority", "impact", "urgency", "contact_type", "category", "subcategory",
                    "u_symptom", "location", "assignment_group", "opened_by", "caller_id"):
        print(f"  {colonne:18} {premier[colonne].nunique():4d} valeurs, {premier[colonne].isna().mean() * 100:5.1f} % manquantes")

    print("\nPart des incidents dont la valeur change entre le premier et le dernier événement :")
    for colonne in ("priority", "impact", "urgency", "contact_type", "category", "subcategory",
                    "u_symptom", "location", "assignment_group", "assigned_to"):
        change = premier[colonne].fillna("∅") != dernier[colonne].fillna("∅")
        print(f"  {colonne:18} {change.mean() * 100:5.1f} %")


def extraire(journal: pd.DataFrame) -> None:
    """Tous les événements de 300 incidents tirés au hasard (graine fixe), au format d'origine."""
    incidents = pd.Series(journal["number"].unique()).sample(n=INCIDENTS_EXTRAIT, random_state=GRAINE)
    colonnes = [c for c in journal.columns if not c.endswith("_date")]
    extrait = journal[journal["number"].isin(incidents)][colonnes]
    EXTRAIT.parent.mkdir(exist_ok=True)
    extrait.fillna("?").to_csv(EXTRAIT, index=False)
    print(f"\nExtrait écrit : {EXTRAIT.relative_to(DOSSIER.parent)} ({extrait.number.nunique()} incidents, {len(extrait)} événements)")


if __name__ == "__main__":
    parametres = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parametres.add_argument("--exemple", action="store_true", help="écrire aussi l'extrait versionné")
    arguments = parametres.parse_args()
    donnees = charger()
    analyser(donnees)
    if arguments.exemple:
        extraire(donnees)
