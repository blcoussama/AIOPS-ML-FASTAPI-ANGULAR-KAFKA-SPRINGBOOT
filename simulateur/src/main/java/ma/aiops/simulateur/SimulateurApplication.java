package ma.aiops.simulateur;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.ConfigurationPropertiesScan;

/** Simulateur de tickets : rejoue l'historique comme un flux d'arrivées et le publie dans Kafka. */
@SpringBootApplication
@ConfigurationPropertiesScan
public class SimulateurApplication {

    public static void main(String[] args) {
        SpringApplication.run(SimulateurApplication.class, args);
    }
}
