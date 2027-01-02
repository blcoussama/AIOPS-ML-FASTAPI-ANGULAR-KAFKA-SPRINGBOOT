package ma.aiops.simulateur;

import com.fasterxml.jackson.annotation.JsonProperty;

/**
 * Contenu d'un message TicketEntrant (docs/contrats/messages/ticket-entrant.schema.json) : uniquement
 * des informations connues à l'ouverture du ticket, jamais de date de résolution, de durée ni de statut final.
 */
public record TicketEntrant(
        String numero,
        String priorite,
        String categorie,
        @JsonProperty("sous_categorie") String sousCategorie,
        String groupe,
        String canal,
        @JsonProperty("ouvert_le") String ouvertLe) {
}
