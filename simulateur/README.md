# Simulateur de tickets

Service Java 21 / Spring Boot 4.1 qui rejoue l'historique des tickets comme s'ils arrivaient en direct : il lit le journal d'incidents, reconstitue chaque ticket tel qu'il était **à son ouverture**, et le publie dans le topic Kafka `tickets-entrants`, dans l'ordre chronologique des ouvertures, à un rythme réglable (un ticket toutes les 2 secondes par défaut).

## Fonctionnement

| Classe | Rôle |
| --- | --- |
| `LecteurJournal` | Lit le journal (une ligne par mise à jour d'un ticket, format décrit dans `donnees/README.md`), ignore les lignes que l'import refuserait, prend les valeurs du **premier événement** de chaque ticket (ordre : heure de mise à jour, puis numéro de mise à jour) avec les mêmes correspondances que l'import (priorités, canaux, « ? » = inconnu), et trie les tickets par date d'ouverture |
| `TicketEntrant`, `Evenement` | Message publié : enveloppe commune `{ evenementId, type, emisLe, source, contenu }` et contenu `TicketEntrant` (numéro, priorité, catégorie, sous-catégorie, groupe, canal, date d'ouverture). Jamais de date de résolution, de durée ni de statut final |
| `Rejeu` | Publie le ticket suivant toutes les N secondes (délai fixe entre deux envois), clé Kafka = numéro du ticket ; états `EN_MARCHE`, `EN_PAUSE`, `TERMINE` |
| `ProprietesSimulateur` | Réglages (`application.yml`) |

Contrat des messages : `docs/contrats/messages/ticket-entrant.schema.json`.

## Réglages

| Variable | Défaut | Rôle |
| --- | --- | --- |
| `KAFKA_BOOTSTRAP_SERVERS` | `localhost:9092` | Serveur Kafka |
| `SIMULATEUR_FICHIER` | `../donnees/exemple/incident_event_log_extrait.csv` | Journal rejoué (l'extrait versionné, ou le jeu complet téléchargé dans `donnees/brutes/`) |
| `SIMULATEUR_RYTHME_SECONDES` | `2` | Secondes entre deux tickets (1 à 60) |
| `SIMULATEUR_DEMARRAGE_AUTOMATIQUE` | `true` | Lance le rejeu dès le démarrage |

## Lancement

```bash
./mvnw verify                 # compilation et tests
./mvnw spring-boot:run        # Kafka doit tourner (docker compose, dossier infrastructure/)
```

Avec Docker Compose (dossier `infrastructure/`) : `docker compose up -d --build simulateur` ; le dossier `donnees/` est monté en lecture seule et `SIMULATEUR_FICHIER` y désigne le journal.

## Tests

- `LecteurJournalTest` : mêmes 300 tickets que l'import du backend sur l'extrait versionné (`src/test/resources/tickets-attendus-extrait.json`), valeurs du premier événement, lignes invalides ignorées.
- `MessageContratTest` : chaque message de l'extrait est valide selon le schéma JSON du contrat ; un message hors contrat est refusé.
- `RejeuTest` : ordre chronologique, clé = numéro du ticket, aucun champ postérieur à l'ouverture, états du rejeu, rythme hors bornes refusé.
