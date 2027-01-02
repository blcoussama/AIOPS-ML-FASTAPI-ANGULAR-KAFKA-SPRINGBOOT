"""Import d'un fichier de tickets (DO-02 à DO-04, DO-07).

1. Lecture (CSV ou JSON, 50 Mo au plus ; fichier refusé si une colonne obligatoire manque).
2. Chaque ligne est gardée telle quelle dans `tickets_bruts`, avec son motif si elle est écartée :
   ligne invalide (règles 5.1-1, 5.1-2) ou doublon (5.1-4 : ligne strictement identique à une ligne déjà lue,
   ou ticket déjà importé). Le numéro de mise à jour (`sys_mod_count`) n'identifie pas un événement :
   la source le réutilise parfois pour deux événements différents.
   Une ligne écartée n'interrompt jamais l'import (5.1-3).
3. Les lignes acceptées sont regroupées par ticket et chaque ticket est reconstitué dans `tickets`.
4. Le rapport (lues, acceptées, rejetées, doublons) est enregistré dans `imports`.

Commande : python -m aiops.donnees.importer <fichier> [--version-jeu <texte>]
"""

import argparse
from collections import defaultdict
from pathlib import Path

from sqlalchemy import insert, select
from sqlalchemy.orm import Session

from aiops.bdd import Import, Ticket, TicketBrut
from aiops.donnees.controles import controler
from aiops.donnees.lecture import lire
from aiops.donnees.reconstitution import reconstituer

TAILLE_PAQUET = 5000


def importer_fichier(
    session: Session,
    contenu: bytes,
    nom_fichier: str,
    version_jeu: str | None = None,
    importe_par: int | None = None,
) -> Import:
    lignes = lire(contenu, nom_fichier)

    rapport = Import(
        fichier=nom_fichier,
        importe_par=importe_par,
        version_jeu=version_jeu,
        lignes_lues=len(lignes),
        lignes_acceptees=0,
        lignes_rejetees=0,
        doublons=0,
    )
    session.add(rapport)
    session.flush()

    deja_importes = _tickets_existants(session, {(ligne.get("number") or "").strip() for ligne in lignes})
    vus: dict[tuple[tuple[str, str], ...], int] = {}
    acceptees: dict[str, list[dict[str, str]]] = defaultdict(list)
    bruts = []
    for numero_ligne, ligne in enumerate(lignes, start=1):
        motif = controler(ligne)
        if motif is not None:
            rapport.lignes_rejetees += 1
        else:
            numero = ligne["number"].strip()
            cle = tuple(sorted(ligne.items()))
            if numero in deja_importes:
                motif = "doublon : ticket déjà importé"
            elif cle in vus:
                motif = f"doublon de la ligne {vus[cle]} (ligne identique)"
            if motif is not None:
                rapport.doublons += 1
            else:
                vus[cle] = numero_ligne
                acceptees[numero].append(ligne)
                rapport.lignes_acceptees += 1
        bruts.append({"import_id": rapport.id, "numero_ligne": numero_ligne, "contenu": ligne, "motif_rejet": motif})

    _inserer_par_paquets(session, TicketBrut, bruts)
    tickets = [reconstituer(evenements) | {"import_id": rapport.id} for evenements in acceptees.values()]
    _inserer_par_paquets(session, Ticket, tickets)
    session.flush()
    return rapport


def _tickets_existants(session: Session, numeros: set[str]) -> set[str]:
    existants: set[str] = set()
    liste = sorted(n for n in numeros if n)
    for debut in range(0, len(liste), TAILLE_PAQUET):
        paquet = liste[debut : debut + TAILLE_PAQUET]
        existants.update(session.scalars(select(Ticket.numero).where(Ticket.numero.in_(paquet))))
    return existants


def _inserer_par_paquets(session: Session, table: type, lignes: list[dict]) -> None:
    for debut in range(0, len(lignes), TAILLE_PAQUET):
        session.execute(insert(table), lignes[debut : debut + TAILLE_PAQUET])


def main() -> None:
    from aiops.commun.base_de_donnees import fabrique_sessions

    parametres = argparse.ArgumentParser(description="Importe un fichier de tickets dans la base aiops.")
    parametres.add_argument("fichier", type=Path)
    parametres.add_argument("--version-jeu", default=None)
    arguments = parametres.parse_args()
    with fabrique_sessions()() as session, session.begin():
        rapport = importer_fichier(
            session, arguments.fichier.read_bytes(), arguments.fichier.name, version_jeu=arguments.version_jeu
        )
        nombre_tickets = session.query(Ticket).filter(Ticket.import_id == rapport.id).count()
        print(
            f"Import n° {rapport.id} : {rapport.lignes_lues} lignes lues, {rapport.lignes_acceptees} acceptées, "
            f"{rapport.lignes_rejetees} rejetées, {rapport.doublons} doublons ; {nombre_tickets} tickets reconstitués."
        )


if __name__ == "__main__":
    main()
