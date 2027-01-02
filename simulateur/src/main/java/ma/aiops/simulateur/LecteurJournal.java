package ma.aiops.simulateur;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.LocalDateTime;
import java.time.ZoneOffset;
import java.time.format.DateTimeFormatter;
import java.time.format.DateTimeParseException;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

/**
 * Lit le journal d'incidents (une ligne par mise à jour d'un ticket, donnees/README.md) et reconstitue chaque ticket
 * tel qu'il était à son OUVERTURE : valeurs lues sur son premier événement (ordre : heure de mise à jour, puis
 * numéro de mise à jour). Mêmes contrôles et mêmes correspondances de valeurs que l'import du backend.
 */
public final class LecteurJournal {

    static final String INCONNU = "?";
    private static final DateTimeFormatter FORMAT_DATE = DateTimeFormatter.ofPattern("d/M/yyyy HH:mm");

    static final Map<String, String> PRIORITES = Map.of(
            "1 - Critical", "CRITIQUE", "2 - High", "HAUTE", "3 - Moderate", "MOYENNE", "4 - Low", "BASSE");
    static final Map<String, String> CANAUX = Map.of(
            "Phone", "telephone", "Email", "email", "Self service", "libre_service", "IVR", "serveur_vocal",
            "Direct opening", "ouverture_directe");
    private static final List<String> ETATS = List.of("New", "Active", "Awaiting User Info", "Awaiting Problem",
            "Awaiting Vendor", "Awaiting Evidence", "Resolved", "Closed", "Canceled");

    private LecteurJournal() {
    }

    /** Les tickets du fichier, triés par date d'ouverture puis par numéro. */
    public static List<TicketEntrant> lire(Path fichier) {
        List<String> lignes;
        try {
            lignes = Files.readAllLines(fichier, StandardCharsets.UTF_8);
        } catch (IOException e) {
            throw new UncheckedIOException("Journal illisible : " + fichier, e);
        }
        return reconstituer(lignes);
    }

    static List<TicketEntrant> reconstituer(List<String> lignes) {
        if (lignes.isEmpty()) {
            return List.of();
        }
        String[] colonnes = lignes.get(0).replace("\uFEFF", "").split(",", -1);
        Map<String, List<Map<String, String>>> parTicket = new LinkedHashMap<>();
        for (String texte : lignes.subList(1, lignes.size())) {
            if (texte.isBlank()) {
                continue;
            }
            String[] valeurs = texte.split(",", -1);
            Map<String, String> ligne = new HashMap<>();
            for (int i = 0; i < colonnes.length && i < valeurs.length; i++) {
                ligne.put(colonnes[i], valeurs[i]);
            }
            if (valide(ligne)) {
                parTicket.computeIfAbsent(ligne.get("number").trim(), n -> new ArrayList<>()).add(ligne);
            }
        }
        List<TicketEntrant> tickets = new ArrayList<>();
        for (List<Map<String, String>> evenements : parTicket.values()) {
            evenements.sort(Comparator
                    .comparing((Map<String, String> e) -> date(e.get("sys_updated_at")).orElse(date(e.get("opened_at")).orElseThrow()))
                    .thenComparingInt(e -> Integer.parseInt(e.get("sys_mod_count").trim())));
            tickets.add(versTicket(evenements.get(0)));
        }
        tickets.sort(Comparator.comparing(TicketEntrant::ouvertLe).thenComparing(TicketEntrant::numero));
        return tickets;
    }

    /** Ligne acceptée par l'import (règles 5.1-1 et 5.1-2) : sinon elle est ignorée, comme un rejet. */
    static boolean valide(Map<String, String> ligne) {
        String numero = texte(ligne.get("number"));
        String compteur = texte(ligne.get("sys_mod_count"));
        Optional<LocalDateTime> ouverture = date(ligne.get("opened_at"));
        if (numero == null || compteur == null || !compteur.chars().allMatch(Character::isDigit) || ouverture.isEmpty()) {
            return false;
        }
        String resolution = texte(ligne.get("resolved_at"));
        if (resolution != null) {
            Optional<LocalDateTime> date = date(resolution);
            if (date.isEmpty() || date.get().isBefore(ouverture.get())) {
                return false;
            }
        }
        return ETATS.contains(ligne.get("incident_state")) && PRIORITES.containsKey(ligne.get("priority"))
                && ("true".equals(ligne.get("made_sla")) || "false".equals(ligne.get("made_sla")));
    }

    static TicketEntrant versTicket(Map<String, String> premier) {
        String categorie = libelle(premier.get("category"));
        String canal = libelle(premier.get("contact_type"));
        return new TicketEntrant(
                premier.get("number").trim(),
                PRIORITES.get(premier.get("priority")),
                categorie == null ? "inconnue" : categorie,
                libelle(premier.get("subcategory")),
                libelle(premier.get("assignment_group")),
                canal == null ? null : CANAUX.getOrDefault(canal, canal.toLowerCase().replaceAll("[^a-z0-9]+", "_")),
                date(premier.get("opened_at")).orElseThrow().atOffset(ZoneOffset.UTC).toInstant().toString());
    }

    static Optional<LocalDateTime> date(String valeur) {
        String texte = texte(valeur);
        if (texte == null) {
            return Optional.empty();
        }
        try {
            return Optional.of(LocalDateTime.parse(texte, FORMAT_DATE));
        } catch (DateTimeParseException e) {
            return Optional.empty();
        }
    }

    static String libelle(String valeur) {
        String texte = texte(valeur);
        return texte == null ? null : texte.replaceAll("\\s+", " ");
    }

    private static String texte(String valeur) {
        if (valeur == null) {
            return null;
        }
        String texte = valeur.strip();
        return texte.isEmpty() || INCONNU.equals(texte) ? null : texte;
    }
}
