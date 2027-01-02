package ma.aiops.simulateur;

import static org.assertj.core.api.Assertions.assertThat;

import java.nio.file.Path;
import java.util.List;

import org.junit.jupiter.api.Test;

import tools.jackson.core.type.TypeReference;
import tools.jackson.databind.json.JsonMapper;

class LecteurJournalTest {

    private static final String ENTETE = "number,incident_state,sys_mod_count,made_sla,opened_at,sys_updated_at,"
            + "contact_type,category,subcategory,priority,assignment_group,resolved_at";

    @Test
    void memesTicketsQueLImportDuBackendSurLExtraitVersionne() throws Exception {
        List<TicketEntrant> lus = LecteurJournal.lire(Path.of("../donnees/exemple/incident_event_log_extrait.csv"));
        List<TicketEntrant> attendus = JsonMapper.builder().build().readValue(
                getClass().getResourceAsStream("/tickets-attendus-extrait.json"), new TypeReference<>() { });
        assertThat(lus).hasSize(300).isEqualTo(attendus);
    }

    @Test
    void valeursLuesAuPremierEvenementEtTriesParOuverture() {
        List<TicketEntrant> tickets = LecteurJournal.reconstituer(List.of(ENTETE,
                "INC2,Closed,3,false,2/3/2016 08:00,5/3/2016 12:00,Phone,Category 9,Sub 1,2 - High,Group 70,3/3/2016 10:00",
                "INC2,New,0,true,2/3/2016 08:00,2/3/2016 08:01,Phone,Category 1,Sub 1,2 - High,Group 56,3/3/2016 10:00",
                "INC1,New,0,true,1/3/2016 08:00,1/3/2016 08:05,Self service,?,?,3 - Moderate,?,?"));
        assertThat(tickets).extracting(TicketEntrant::numero).containsExactly("INC1", "INC2");
        assertThat(tickets.get(1)).isEqualTo(new TicketEntrant("INC2", "HAUTE", "Category 1", "Sub 1", "Group 56",
                "telephone", "2016-03-02T08:00:00Z"));
        assertThat(tickets.get(0)).isEqualTo(new TicketEntrant("INC1", "MOYENNE", "inconnue", null, null,
                "libre_service", "2016-03-01T08:00:00Z"));
    }

    @Test
    void lignesRejeteesParLImportIgnorees() {
        List<TicketEntrant> tickets = LecteurJournal.reconstituer(List.of(ENTETE,
                "INC1,-100,0,true,1/3/2016 08:00,1/3/2016 08:05,Phone,C,S,3 - Moderate,G,?",
                "INC2,New,0,true,1/3/2016 08:00,1/3/2016 08:05,Phone,C,S,3 - Moderate,G,29/2/2016 10:00",
                "?,New,0,true,1/3/2016 08:00,1/3/2016 08:05,Phone,C,S,3 - Moderate,G,?",
                "INC3,New,0,true,?,1/3/2016 08:05,Phone,C,S,3 - Moderate,G,?"));
        assertThat(tickets).isEmpty();
    }
}
