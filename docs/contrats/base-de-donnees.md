# Schéma de la base de données

Base PostgreSQL `aiops`, partagée par l'API et le service de calcul du risque. Le schéma est créé et modifié **uniquement par des migrations Alembic** (`backend/migrations/`). Horodatages en `timestamptz` (UTC).

## Énumérations

| Type | Valeurs |
| --- | --- |
| `priorite` | `CRITIQUE`, `HAUTE`, `MOYENNE`, `BASSE` |
| `statut` | `NOUVEAU`, `EN_COURS`, `EN_ATTENTE`, `RESOLU`, `FERME`, `ANNULE` |
| `classe_risque` | `FAIBLE`, `MOYEN`, `ELEVE` |
| `origine_prediction` | `DEMANDE`, `TEMPS_REEL` |
| `role` | `AGENT`, `RESPONSABLE`, `DATA_SCIENTIST`, `ADMIN` |
| `algorithme` | `BASELINE`, `REGRESSION_LOGISTIQUE`, `RANDOM_FOREST` |

Les listes `priorite` et `statut` pourront être ajustées aux valeurs réellement présentes dans le jeu de données retenu ; la correspondance avec les valeurs d'origine est décrite dans `donnees/README.md`.

## Tables

### `utilisateurs`

| Colonne | Type | Contrainte |
| --- | --- | --- |
| `id` | `integer` | clé primaire, identité |
| `identifiant` | `text` | non nul, unique |
| `mot_de_passe` | `text` | non nul — empreinte bcrypt, jamais le mot de passe |
| `role` | `role` | non nul |

Quatre comptes fictifs de démonstration (un par rôle) sont créés par une migration ; leurs mots de passe viennent des variables d'environnement.

### `imports`

| Colonne | Type | Contrainte |
| --- | --- | --- |
| `id` | `integer` | clé primaire, identité |
| `fichier` | `text` | non nul |
| `importe_le` | `timestamptz` | non nul, défaut `now()` |
| `importe_par` | `integer` | référence `utilisateurs(id)`, peut être nul (import en ligne de commande) |
| `lignes_lues`, `lignes_acceptees`, `lignes_rejetees`, `doublons` | `integer` | non nuls, ≥ 0 |
| `version_jeu` | `text` | peut être nul |

### `tickets_bruts`

Chaque ligne lue, telle quelle, pour pouvoir refaire le nettoyage.

| Colonne | Type | Contrainte |
| --- | --- | --- |
| `id` | `bigint` | clé primaire, identité |
| `import_id` | `integer` | non nul, référence `imports(id)` |
| `numero_ligne` | `integer` | non nul ; unique avec `import_id` |
| `contenu` | `jsonb` | non nul — la ligne d'origine, sans modification |
| `motif_rejet` | `text` | nul si la ligne est acceptée |

### `tickets`

Les tickets nettoyés, utilisés par le modèle et les indicateurs.

| Colonne | Type | Contrainte |
| --- | --- | --- |
| `id` | `bigint` | clé primaire, identité |
| `numero` | `text` | non nul, unique |
| `ouvert_le` | `timestamptz` | non nul |
| `resolu_le` | `timestamptz` | nul si non résolu ; `CHECK (resolu_le IS NULL OR resolu_le >= ouvert_le)` |
| `priorite` | `priorite` | non nul |
| `statut` | `statut` | non nul |
| `categorie` | `text` | non nul |
| `sous_categorie`, `groupe`, `canal` | `text` | peuvent être nuls ; `canal` : `telephone`, `email`, `libre_service`, `serveur_vocal`, `ouverture_directe` |
| `valeurs_origine` | `jsonb` | non nul — priorité, catégorie et statut avant normalisation |
| `delai_promis_minutes` | `integer` | nul si inconnu ; ≥ 0 |
| `duree_resolution_minutes` | `numeric(12,2)` | nul si non résolu ; ≥ 0 — **jamais une variable du modèle** |
| `duree_aberrante` | `boolean` | non nul, défaut `false` — vrai si la durée dépasse 90 jours : signalée, exclue des indicateurs de délai, jamais modifiée |
| `sla_depasse` | `boolean` | nul si la cible est inconnue |
| `import_id` | `integer` | non nul, référence `imports(id)` |

Index : `ouvert_le`, `(priorite, statut)`, `categorie`.

### `modeles`

| Colonne | Type | Contrainte |
| --- | --- | --- |
| `version` | `text` | clé primaire (exemple `rf-v1`) |
| `algorithme` | `algorithme` | non nul |
| `entraine_le` | `timestamptz` | non nul |
| `version_jeu` | `text` | non nul |
| `variables` | `jsonb` | non nul — liste des variables d'entrée |
| `parametres` | `jsonb` | non nul — paramètres et graine aléatoire |
| `metriques` | `jsonb` | non nul — precision, recall, F1, matrice de confusion, PR-AUC, taille du jeu de test |
| `chemin_artefact` | `text` | non nul — `artefacts/<version>/modele.joblib` |
| `en_service` | `boolean` | non nul, défaut `false` ; index unique partiel `WHERE en_service` (un seul modèle en service) |

### `predictions`

| Colonne | Type | Contrainte |
| --- | --- | --- |
| `id` | `bigint` | clé primaire, identité |
| `numero_ticket` | `text` | nul pour un ticket saisi à la main |
| `calculee_le` | `timestamptz` | non nul, défaut `now()` |
| `entrees` | `jsonb` | non nul — les informations reçues |
| `probabilite` | `numeric(5,4)` | non nul ; `CHECK (probabilite BETWEEN 0 AND 1)` |
| `classe_risque` | `classe_risque` | non nul |
| `version_modele` | `text` | non nul, référence `modeles(version)` |
| `origine` | `origine_prediction` | non nul |
| `evenement_id` | `text` | **unique** ; nul pour une demande — un ticket reçu deux fois n'est noté qu'une fois |
| `demandee_par` | `integer` | référence `utilisateurs(id)` ; nul en temps réel |

Index : `calculee_le`, `(numero_ticket, calculee_le)`.

### `parametres`

| Colonne | Type | Contrainte |
| --- | --- | --- |
| `cle` | `text` | clé primaire : `seuil_moyen`, `seuil_eleve`, `rythme_simulateur_secondes` |
| `valeur` | `text` | non nul |
| `modifie_par` | `integer` | référence `utilisateurs(id)`, peut être nul |
| `modifie_le` | `timestamptz` | non nul, défaut `now()` |

Valeurs initiales : `rythme_simulateur_secondes = 2` ; les seuils sont fixés après l'évaluation du premier modèle.
