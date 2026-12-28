# Contrats

Interfaces stables entre les parties de la plateforme :

- `openapi.yaml` : contrat de l'API REST.
- `messages/` : schémas JSON des messages Kafka (`TicketEntrant`, `TicketNote`).
- Schéma de la base : tables et énumérations.

Format d'erreur commun de l'API : `{ status, code, message, horodatage, details? }`.
