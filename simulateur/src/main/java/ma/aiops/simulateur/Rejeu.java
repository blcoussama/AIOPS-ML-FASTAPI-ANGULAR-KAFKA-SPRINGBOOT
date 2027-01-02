package ma.aiops.simulateur;

import java.time.Instant;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.ScheduledFuture;
import java.util.concurrent.TimeUnit;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.EventListener;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.stereotype.Service;

import jakarta.annotation.PreDestroy;
import tools.jackson.databind.json.JsonMapper;

/**
 * Rejoue les tickets dans l'ordre chronologique de leur ouverture et publie chacun dans le topic tickets-entrants
 * (clé = numéro du ticket, pour garder l'ordre des messages d'un même ticket), un ticket toutes les N secondes.
 */
@Service
public class Rejeu {

    public enum Etat { EN_MARCHE, EN_PAUSE, TERMINE }

    private static final Logger log = LoggerFactory.getLogger(Rejeu.class);

    private final ProprietesSimulateur proprietes;
    private final KafkaTemplate<String, String> kafka;
    private final JsonMapper json;
    private final ScheduledExecutorService horloge = Executors.newSingleThreadScheduledExecutor();
    private final List<TicketEntrant> tickets;

    private ScheduledFuture<?> tache;
    private int suivant;
    private int rythmeSecondes;
    private String dernierTicket;

    public Rejeu(ProprietesSimulateur proprietes, KafkaTemplate<String, String> kafka, JsonMapper json) {
        this.proprietes = proprietes;
        this.kafka = kafka;
        this.json = json;
        this.rythmeSecondes = proprietes.rythmeSecondes();
        this.tickets = LecteurJournal.lire(proprietes.fichier());
        log.info("{} tickets à rejouer depuis {}", tickets.size(), proprietes.fichier());
    }

    @EventListener(ApplicationReadyEvent.class)
    void auDemarrage() {
        if (proprietes.demarrageAutomatique()) {
            demarrer();
        }
    }

    /** Délai fixe entre deux envois : un envoi retardé (Kafka pas encore joint) n'est pas rattrapé en rafale. */
    public synchronized void demarrer() {
        if (tache == null && suivant < tickets.size()) {
            tache = horloge.scheduleWithFixedDelay(this::publierSuivant, 0, rythmeSecondes, TimeUnit.SECONDS);
        }
    }

    public synchronized void arreter() {
        if (tache != null) {
            tache.cancel(false);
            tache = null;
        }
    }

    public synchronized void changerRythme(int secondes) {
        if (secondes < 1 || secondes > 60) {
            throw new IllegalArgumentException("Le rythme doit être compris entre 1 et 60 secondes.");
        }
        rythmeSecondes = secondes;
        if (tache != null) {
            arreter();
            demarrer();
        }
    }

    /** Publie le ticket suivant ; arrête le rejeu quand tous les tickets ont été publiés. */
    public synchronized void publierSuivant() {
        if (suivant >= tickets.size()) {
            arreter();
            return;
        }
        TicketEntrant ticket = tickets.get(suivant);
        Evenement evenement = new Evenement(UUID.randomUUID().toString(), "TicketEntrant", Instant.now().toString(),
                "simulateur", ticket);
        kafka.send(proprietes.topic(), ticket.numero(), json.writeValueAsString(evenement))
                .whenComplete((envoi, erreur) -> {
                    if (erreur != null) {
                        log.error("Ticket {} non publié : {}", ticket.numero(), erreur.toString());
                    }
                });
        suivant++;
        dernierTicket = ticket.numero();
        if (suivant >= tickets.size()) {
            arreter();
            log.info("Rejeu terminé : {} tickets publiés", suivant);
        }
    }

    public synchronized Etat etat() {
        if (suivant >= tickets.size()) {
            return Etat.TERMINE;
        }
        return tache != null ? Etat.EN_MARCHE : Etat.EN_PAUSE;
    }

    public synchronized int ticketsPublies() {
        return suivant;
    }

    public synchronized int ticketsRestants() {
        return tickets.size() - suivant;
    }

    public synchronized int rythmeSecondes() {
        return rythmeSecondes;
    }

    public synchronized String dernierTicket() {
        return dernierTicket;
    }

    @PreDestroy
    void fermer() {
        horloge.shutdownNow();
    }
}
