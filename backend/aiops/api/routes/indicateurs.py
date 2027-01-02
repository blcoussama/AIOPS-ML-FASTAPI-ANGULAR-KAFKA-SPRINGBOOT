"""Indicateurs du support (règle 5.6), calculés dans la base selon les filtres choisis."""

from fastapi import APIRouter, Depends
from sqlalchemy import Date, case, cast, func, select
from sqlalchemy.orm import Session

from aiops.api.dependances import session_base
from aiops.api.filtres import Filtres, filtres
from aiops.api.requetes import STATUTS_OUVERTS, predictions_a_risque
from aiops.api.schemas import DelaiResolution, FiltresRappel, Indicateurs, VolumeJour
from aiops.api.securite import TOUS, UtilisateurConnecte, exiger
from aiops.bdd import Ticket
from aiops.bdd.enumerations import Statut

routeur = APIRouter(tags=["Tickets et indicateurs"])


def _pourcentage(numerateur: int, denominateur: int) -> float | None:
    return round(numerateur / denominateur * 100, 1) if denominateur else None


@routeur.get(
    "/api/indicateurs", response_model=Indicateurs, summary="Indicateurs selon les mêmes filtres que les tickets"
)
def lire_indicateurs(
    choix: Filtres = Depends(filtres),
    session: Session = Depends(session_base),
    _: UtilisateurConnecte = Depends(exiger(*TOUS)),
) -> Indicateurs:
    non_annules = choix.appliquer(select(Ticket).where(Ticket.statut != Statut.ANNULE)).subquery()
    t = non_annules.c

    volume = session.scalar(select(func.count()).select_from(non_annules)) or 0
    backlog = session.scalar(select(func.count()).where(t.statut.in_(STATUTS_OUVERTS))) or 0

    # Délai : tickets résolus seulement, durées aberrantes (plus de 90 jours) exclues
    heures = t.duree_resolution_minutes / 60.0
    resolus = (t.resolu_le.is_not(None), t.duree_aberrante.is_(False))
    mediane, moyenne = session.execute(
        select(func.percentile_cont(0.5).within_group(heures), func.avg(heures)).where(*resolus)
    ).one()

    # Taux de respect : tickets résolus dont le respect du SLA est connu
    connus = (t.resolu_le.is_not(None), t.sla_depasse.is_not(None))
    avec_cible, respectes = session.execute(
        select(func.count(), func.sum(case((t.sla_depasse.is_(False), 1), else_=0))).where(*connus)
    ).one()
    taux_respect = _pourcentage(int(respectes or 0), int(avec_cible or 0))

    # Tickets à risque dans les filtres : dernière prédiction ELEVE, ticket ouvert
    a_risque_requete = predictions_a_risque().subquery()
    a_risque = (
        session.scalar(
            select(func.count())
            .select_from(a_risque_requete)
            .join(non_annules, non_annules.c.numero == a_risque_requete.c.numero_ticket)
        )
        or 0
    )
    if not (choix.debut or choix.fin or choix.priorite or choix.categorie or choix.statut):
        # Sans filtre, les tickets reçus en temps réel (absents de `tickets`) comptent aussi
        a_risque = session.scalar(select(func.count()).select_from(a_risque_requete)) or 0

    repartitions = {}
    for nom in ("priorite", "statut", "categorie"):
        colonne = getattr(t, nom)
        lignes = session.execute(select(colonne, func.count()).group_by(colonne).order_by(func.count().desc()))
        repartitions[nom] = {getattr(valeur, "value", valeur): n for valeur, n in lignes}

    jour = cast(func.timezone("UTC", t.ouvert_le), Date)
    evolution = [
        VolumeJour(date=d, volume=n)
        for d, n in session.execute(select(jour, func.count()).group_by(jour).order_by(jour))
    ]

    return Indicateurs(
        filtres=FiltresRappel(**choix.rappel()),
        volume=volume,
        backlog=backlog,
        delai_resolution_heures=DelaiResolution(
            mediane=round(float(mediane), 2) if mediane is not None else None,
            moyenne=round(float(moyenne), 2) if moyenne is not None else None,
        ),
        taux_respect_sla=taux_respect,
        taux_depassement=round(100 - taux_respect, 1) if taux_respect is not None else None,
        tickets_dans_delai=int(respectes or 0),
        tickets_hors_delai=int(avec_cible or 0) - int(respectes or 0),
        tickets_a_risque=a_risque,
        repartitions=repartitions,
        evolution=evolution,
    )
