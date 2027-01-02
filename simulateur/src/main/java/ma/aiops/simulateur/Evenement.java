package ma.aiops.simulateur;

/** Enveloppe commune des messages Kafka (docs/contrats/messages/enveloppe.schema.json). */
public record Evenement(String evenementId, String type, String emisLe, String source, TicketEntrant contenu) {
}
