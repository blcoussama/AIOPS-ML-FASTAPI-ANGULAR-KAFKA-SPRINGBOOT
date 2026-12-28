# Backend — données, modèle, API et calcul du risque

Application Python modulaire (paquet `aiops`) :

| Module | Rôle |
| --- | --- |
| `aiops/commun` | Configuration, connexion à la base, journaux |
| `aiops/bdd` | Tables et migrations (PostgreSQL, Alembic) |
| `aiops/donnees` | Import des tickets, contrôles, normalisation, rapport de qualité |
| `aiops/modele` | Cible, séparation chronologique, entraînement, évaluation, versions |
| `aiops/api` | API FastAPI (port 8000), documentation sur `/docs` |
| `aiops/temps_reel` | Calcul du risque des tickets reçus par Kafka |

Le modèle ne reçoit que les informations connues à l'ouverture d'un ticket. Installation et commandes : à venir avec le code.
