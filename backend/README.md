# Backend — données, modèle, API et calcul du risque

Application Python modulaire (paquet `aiops`) :

| Module | Rôle |
| --- | --- |
| `aiops/commun` | Configuration (variables d'environnement), connexion à la base |
| `aiops/bdd` | Tables et énumérations de la base PostgreSQL `aiops` |
| `aiops/donnees` | Import des tickets, contrôles, normalisation, rapport de qualité |
| `aiops/modele` | Cible, séparation chronologique, entraînement, évaluation, versions |
| `aiops/api` | API FastAPI (port 8000), documentation sur `/docs` |
| `aiops/temps_reel` | Calcul du risque des tickets reçus par Kafka |

Le modèle ne reçoit que les informations connues à l'ouverture d'un ticket.

## Installation

Python 3.12 ou plus récent :

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

## Base de données

La base est décrite par `docs/contrats/base-de-donnees.md` et créée **uniquement** par les migrations Alembic (`migrations/versions/`). Avec l'infrastructure démarrée (`infrastructure/README.md`) :

```bash
export POSTGRES_USER=aiops POSTGRES_PASSWORD=<mot de passe du .env> POSTGRES_HOST=localhost POSTGRES_PORT=5432
alembic upgrade head       # crée ou met à jour le schéma
alembic downgrade base     # retire tout le schéma
```

`AIOPS_DATABASE_URL` (par exemple `postgresql+psycopg://utilisateur:motdepasse@localhost:5432/aiops`) remplace les variables `POSTGRES_*`.

## Import des tickets

```bash
bash ../donnees/telecharger.sh                                   # jeu complet dans donnees/brutes/
python -m aiops.donnees.importer ../donnees/brutes/incident_event_log.csv --version-jeu uci-498-2019-07-14
```

L'import lit un fichier CSV ou JSON (50 Mo au plus) au format du journal d'événements (`donnees/README.md`) :

- chaque ligne lue est gardée telle quelle dans `tickets_bruts`, avec son motif si elle est écartée ;
- une ligne invalide (identifiant absent, date d'ouverture invalide, résolution avant l'ouverture, état ou priorité inconnus) est rejetée **sans interrompre l'import** ;
- une ligne strictement identique à une ligne déjà lue, ou un ticket déjà en base, est un doublon ;
- chaque ticket est reconstitué dans `tickets` : valeurs d'ouverture lues sur son **premier** événement, statut, résolution et SLA dépassé sur son **dernier** ;
- le rapport (lignes lues, acceptées, rejetées, doublons) est enregistré dans `imports`.

Un fichier sans l'une des colonnes obligatoires est refusé en entier (`COLONNE_MANQUANTE`).

Les valeurs sont normalisées à la reconstitution (canal, libellés, valeurs manquantes, durées de plus de 90 jours signalées comme aberrantes) selon les règles écrites dans `donnees/README.md`.

```bash
python -m aiops.donnees.qualite            # rapport de qualité du dernier import (JSON)
python -m aiops.donnees.qualite --import 3 # d'un import donné
```

## Tests

```bash
ruff check .
AIOPS_DATABASE_URL=postgresql+psycopg://aiops:<mot de passe>@localhost:5432/aiops pytest -q
```

Les tests de base de données créent leur propre base temporaire sur ce serveur puis la suppriment : ils ne touchent jamais à la base `aiops`. Sans `AIOPS_DATABASE_URL`, ils sont sautés.
