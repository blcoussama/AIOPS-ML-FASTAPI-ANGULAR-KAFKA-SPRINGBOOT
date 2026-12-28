# Contrats

Interfaces stables entre les parties de la plateforme. Une partie qui les utilise s'y conforme ; un changement de contrat passe par une Pull Request qui met à jour ce dossier.

| Fichier | Contenu |
| --- | --- |
| `openapi.yaml` | Contrat de l'API REST (port 8000), appelée par l'interface |
| `simulateur-openapi.yaml` | API interne du simulateur (port 8090), appelée seulement par l'API |
| `messages/enveloppe.schema.json` | Enveloppe commune des messages Kafka |
| `messages/ticket-entrant.schema.json` | `TicketEntrant` (topic `tickets-entrants`, produit par le simulateur) |
| `messages/ticket-note.schema.json` | `TicketNote` (topic `tickets-notes`, produit par le calcul du risque) |
| `messages/exemples/` | Un exemple valide de chaque message, et un exemple invalide (champ interdit) |
| `base-de-donnees.md` | Tables, colonnes, contraintes et énumérations de la base `aiops` |

## Règles communes

- **Informations connues à l'ouverture seulement** : ni la demande de prédiction ni `TicketEntrant` n'acceptent de champ postérieur à l'ouverture (date de résolution, durée, statut final, réaffectations). Les schémas refusent tout champ non prévu.
- **Horodatages** : ISO 8601 en UTC, suffixe `Z`.
- **Noms** : domaine en français sans accents ; champs en `snake_case`, sauf l'enveloppe Kafka (`evenementId`, `emisLe`).
- **Erreurs de l'API** : `{ status, code, message, horodatage, details? }`, `code` en majuscules, `message` en français.

## Kafka

| Topic | Produit par | Lu par | Message |
| --- | --- | --- | --- |
| `tickets-entrants` | simulateur | calcul du risque | `TicketEntrant` |
| `tickets-notes` | calcul du risque | API | `TicketNote` |
| `tickets-entrants.erreurs` | calcul du risque | — | message illisible, mis de côté tel quel |

- Clé de partition : le numéro du ticket.
- Le calcul du risque est **idempotent** : un `evenementId` déjà enregistré (`predictions.evenement_id`) est ignoré.
- Un message illisible ou non conforme au schéma est journalisé et copié dans `tickets-entrants.erreurs`, sans bloquer les suivants.
- Producteur et consommateur sont testés contre ces schémas.

## Flux temps réel vers l'interface

`GET /api/flux` (Server-Sent Events) : un événement `ticket-note` par ticket noté, `id` = `evenementId`, `data` = contenu du message `TicketNote`. Après une coupure, l'interface recharge les dernières prédictions avec `GET /api/predictions?origine=TEMPS_REEL&limite=50`.
