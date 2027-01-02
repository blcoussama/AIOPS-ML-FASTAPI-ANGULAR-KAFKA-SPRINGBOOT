"""Jeu d'apprentissage (règle 5.2) : les tickets dont la cible est connue, avec leurs variables d'ouverture.
Cible : `sla_depasse` = made_sla faux au dernier événement du ticket (5.2-2, validée le 2/1/2027)."""

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from aiops.bdd import Ticket
from aiops.modele.variables import CIBLE, VARIABLES_AUTORISEES, verifier_variables


def charger_jeu(session: Session, import_id: int | None = None) -> pd.DataFrame:
    """Une ligne par ticket dont la cible est connue (les autres sont exclus, 5.2-3) : numero, variables, cible."""
    verifier_variables(VARIABLES_AUTORISEES)
    colonnes = [Ticket.numero, *(getattr(Ticket, nom) for nom in VARIABLES_AUTORISEES), Ticket.sla_depasse]
    requete = select(*colonnes).where(Ticket.sla_depasse.is_not(None))
    if import_id is not None:
        requete = requete.where(Ticket.import_id == import_id)
    lignes = session.execute(requete.order_by(Ticket.ouvert_le, Ticket.numero)).all()
    jeu = pd.DataFrame(lignes, columns=["numero", *VARIABLES_AUTORISEES, CIBLE])
    for nom in ("priorite",):
        jeu[nom] = jeu[nom].map(lambda valeur: getattr(valeur, "value", valeur))
    jeu[CIBLE] = jeu[CIBLE].astype(bool)
    jeu["ouvert_le"] = pd.to_datetime(jeu["ouvert_le"], utc=True)
    return jeu
