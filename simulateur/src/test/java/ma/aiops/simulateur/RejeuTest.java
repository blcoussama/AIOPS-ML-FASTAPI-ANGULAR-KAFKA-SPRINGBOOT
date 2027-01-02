package ma.aiops.simulateur;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import java.nio.file.Path;
import java.util.List;
import java.util.concurrent.CompletableFuture;

import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.kafka.core.KafkaTemplate;

import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;

class RejeuTest {

    private static final Path EXTRAIT = Path.of("../donnees/exemple/incident_event_log_extrait.csv");

    @SuppressWarnings("unchecked")
    private final KafkaTemplate<String, String> kafka = mock(KafkaTemplate.class);
    private final JsonMapper json = JsonMapper.builder().build();

    private Rejeu rejeu() {
        when(kafka.send(anyString(), anyString(), anyString())).thenReturn(new CompletableFuture<>());
        return new Rejeu(new ProprietesSimulateur(EXTRAIT, "tickets-entrants", 2, false), kafka, json);
    }

    @Test
    void publieLesTicketsDansLOrdreChronologiqueAvecLeNumeroCommeCle() {
        Rejeu rejeu = rejeu();
        List<TicketEntrant> tickets = LecteurJournal.lire(EXTRAIT);
        for (int i = 0; i < 3; i++) {
            rejeu.publierSuivant();
        }
        ArgumentCaptor<String> cles = ArgumentCaptor.forClass(String.class);
        ArgumentCaptor<String> messages = ArgumentCaptor.forClass(String.class);
        verify(kafka, times(3)).send(eq("tickets-entrants"), cles.capture(), messages.capture());
        assertThat(cles.getAllValues()).containsExactly(tickets.get(0).numero(), tickets.get(1).numero(),
                tickets.get(2).numero());
        JsonNode premier = json.readTree(messages.getAllValues().get(0));
        assertThat(premier.get("type").asString()).isEqualTo("TicketEntrant");
        assertThat(premier.get("source").asString()).isEqualTo("simulateur");
        assertThat(premier.get("contenu").get("numero").asString()).isEqualTo(tickets.get(0).numero());
        assertThat(premier.get("contenu").has("resolu_le")).isFalse();
        assertThat(rejeu.ticketsPublies()).isEqualTo(3);
        assertThat(rejeu.dernierTicket()).isEqualTo(tickets.get(2).numero());
    }

    @Test
    void etatsDuRejeu() {
        Rejeu rejeu = rejeu();
        assertThat(rejeu.etat()).isEqualTo(Rejeu.Etat.EN_PAUSE);
        rejeu.changerRythme(60);
        rejeu.demarrer();
        assertThat(rejeu.etat()).isEqualTo(Rejeu.Etat.EN_MARCHE);
        rejeu.arreter();
        assertThat(rejeu.etat()).isEqualTo(Rejeu.Etat.EN_PAUSE);
        while (rejeu.ticketsRestants() > 0) {
            rejeu.publierSuivant();
        }
        assertThat(rejeu.etat()).isEqualTo(Rejeu.Etat.TERMINE);
        assertThat(rejeu.ticketsPublies()).isEqualTo(300);
    }

    @Test
    void rythmeHorsBornesRefuse() {
        Rejeu rejeu = rejeu();
        assertThatThrownBy(() -> rejeu.changerRythme(0)).isInstanceOf(IllegalArgumentException.class);
        assertThatThrownBy(() -> new ProprietesSimulateur(EXTRAIT, "t", 61, false))
                .isInstanceOf(IllegalArgumentException.class);
    }
}
