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

## Tests

```bash
ruff check .
AIOPS_DATABASE_URL=postgresql+psycopg://aiops:<mot de passe>@localhost:5432/aiops pytest -q
```

Les tests de base de données créent leur propre base temporaire sur ce serveur puis la suppriment : ils ne touchent jamais à la base `aiops`. Sans `AIOPS_DATABASE_URL`, ils sont sautés.
