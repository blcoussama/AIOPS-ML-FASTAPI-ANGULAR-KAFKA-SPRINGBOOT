# Simulateur de tickets

Service Java 21 / Spring Boot (port 8090) qui rejoue l'historique des tickets dans l'ordre chronologique et les publie dans le topic Kafka `tickets-entrants`, à un rythme réglable. Format des messages : `docs/contrats/messages/`.
