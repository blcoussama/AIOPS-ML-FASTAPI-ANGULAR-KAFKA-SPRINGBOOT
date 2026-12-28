# Infrastructure

Docker Compose de la plateforme. Pour l'instant : PostgreSQL (base `aiops`), Kafka en mode KRaft et Kafka UI. L'API, le calcul du risque, le simulateur, l'interface, MLflow, Prometheus et Grafana s'y ajouteront.

## Démarrer

Prérequis : Docker Desktop (ou Docker Engine avec Compose v2).

```bash
cd infrastructure
cp .env.example .env      # puis remplacer « changer-moi » par un vrai mot de passe
docker compose up -d      # premier lancement : téléchargement des images, quelques minutes
docker compose ps         # postgres, kafka et kafka-ui « (healthy) » ; kafka-topics « Exited (0) »
```

## Ports et consoles

| Service | Depuis le poste | Depuis un conteneur |
| --- | --- | --- |
| PostgreSQL, base `aiops` | `localhost:5432` | `postgres:5432` |
| Kafka | `localhost:9092` | `kafka:9092` |
| Kafka UI | http://localhost:8085 | — |

Les ports publiés se changent dans `.env` (`POSTGRES_PORT`, `KAFKA_PORT`, `KAFKA_UI_PORT`) si l'un d'eux est déjà pris sur le poste.

## Topics Kafka

Créés au démarrage par le conteneur `kafka-topics` (3 partitions chacun, clé = numéro du ticket) :

| Topic | Produit par | Lu par |
| --- | --- | --- |
| `tickets-entrants` | simulateur | calcul du risque |
| `tickets-notes` | calcul du risque | API |
| `tickets-entrants.erreurs` | calcul du risque (messages illisibles) | — |

Format des messages : `docs/contrats/messages/`.

## Vérifier

```bash
docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d aiops -c "select current_database()"'
docker compose exec -T kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server kafka:9092 --list
```

## Arrêter

```bash
docker compose down       # arrête les conteneurs, les données restent dans les volumes
```

`docker compose down -v` efface aussi les volumes, donc la base et les messages : à n'utiliser que pour repartir de zéro.
