package ma.aiops.simulateur;

import static org.assertj.core.api.Assertions.assertThat;

import java.nio.file.Path;
import java.util.List;
import java.util.Set;
import java.util.UUID;

import org.junit.jupiter.api.Test;

import com.networknt.schema.JsonSchema;
import com.networknt.schema.JsonSchemaFactory;
import com.networknt.schema.SchemaLocation;
import com.networknt.schema.SchemaValidatorsConfig;
import com.networknt.schema.SpecVersion;
import com.networknt.schema.ValidationMessage;

import tools.jackson.databind.json.JsonMapper;

/** Chaque message produit est valide selon le schéma du contrat (règle 5.7-5). */
class MessageContratTest {

    private static final Path CONTRATS = Path.of("../docs/contrats/messages").toAbsolutePath().normalize();

    private final JsonSchema schema = JsonSchemaFactory
            .getInstance(SpecVersion.VersionFlag.V202012, fabrique -> fabrique.schemaMappers(
                    correspondances -> correspondances.mapPrefix("https://aiops.local/contrats/messages/",
                            CONTRATS.toUri().toString())))
            .getSchema(SchemaLocation.of("https://aiops.local/contrats/messages/ticket-entrant.schema.json"),
                    SchemaValidatorsConfig.builder().formatAssertionsEnabled(true).build());

    private Set<ValidationMessage> valider(Evenement evenement) throws Exception {
        String texte = JsonMapper.builder().build().writeValueAsString(evenement);
        return schema.validate(new com.fasterxml.jackson.databind.ObjectMapper().readTree(texte));
    }

    @Test
    void tousLesMessagesDeLExtraitSontValides() throws Exception {
        List<TicketEntrant> tickets = LecteurJournal.lire(Path.of("../donnees/exemple/incident_event_log_extrait.csv"));
        for (TicketEntrant ticket : tickets) {
            Evenement evenement = new Evenement(UUID.randomUUID().toString(), "TicketEntrant",
                    "2027-01-02T10:00:00Z", "simulateur", ticket);
            assertThat(valider(evenement)).as(ticket.numero()).isEmpty();
        }
    }

    @Test
    void unMessageHorsContratEstRefuse() throws Exception {
        TicketEntrant ticket = new TicketEntrant("INC1", "URGENTE", "c", null, null, null, "2016-03-01T08:00:00Z");
        assertThat(valider(new Evenement(UUID.randomUUID().toString(), "TicketEntrant", "2027-01-02T10:00:00Z",
                "simulateur", ticket))).isNotEmpty();
    }
}
