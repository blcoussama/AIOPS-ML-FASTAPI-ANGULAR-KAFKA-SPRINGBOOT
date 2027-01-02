package ma.aiops.simulateur;

import java.nio.file.Path;

import org.springframework.boot.context.properties.ConfigurationProperties;

/** Réglages du simulateur (application.yml, variables d'environnement SIMULATEUR_*). */
@ConfigurationProperties(prefix = "simulateur")
public record ProprietesSimulateur(Path fichier, String topic, int rythmeSecondes, boolean demarrageAutomatique) {

    public ProprietesSimulateur {
        if (rythmeSecondes < 1 || rythmeSecondes > 60) {
            throw new IllegalArgumentException("Le rythme doit être compris entre 1 et 60 secondes.");
        }
    }
}
