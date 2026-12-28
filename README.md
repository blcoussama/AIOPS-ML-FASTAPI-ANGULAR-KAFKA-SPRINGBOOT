# AIOps — Intelligent IT Operations Platform

Plateforme d'aide à la décision pour les équipes de support informatique : elle importe un historique de tickets d'incidents, entraîne un modèle qui estime **dès l'ouverture d'un ticket** son risque de dépasser le SLA, expose la prédiction par une API et l'affiche dans un tableau de bord. Un simulateur rejoue les tickets dans Kafka pour une notation en temps réel.

## Architecture

| Partie | Technologie | Dossier |
| --- | --- | --- |
| API et calcul du risque | Python, FastAPI, scikit-learn, Pandas | `backend/` |
| Simulateur de tickets | Java 21, Spring Boot, Spring for Apache Kafka | `simulateur/` |
| Interface | Angular | `frontend/` |
| Infrastructure | Docker Compose, PostgreSQL, Kafka, MLflow, Prometheus, Grafana | `infrastructure/` |
| Contrats | OpenAPI, schémas JSON des messages | `docs/contrats/` |

## Démarrage

Infrastructure locale (PostgreSQL, Kafka, Kafka UI) : voir [`infrastructure/README.md`](infrastructure/README.md). Les instructions des autres composants seront ajoutées avec eux.

## Intégration continue

Chaque Pull Request vers `main` est vérifiée par GitHub Actions (`.github/workflows/ci.yml`) : `backend` (Ruff et pytest), `front` (construction et tests de l'interface) et `simulateur` (`./mvnw verify`). Les trois contrôles doivent réussir pour fusionner.
