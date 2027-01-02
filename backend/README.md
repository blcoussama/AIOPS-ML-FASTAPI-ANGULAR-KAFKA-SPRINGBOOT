# Backend — données, modèle, API et calcul du risque

Application Python modulaire (paquet `aiops`) :

| Module | Rôle |
| --- | --- |
| `aiops/commun` | Configuration (variables d'environnement), connexion à la base |
| `aiops/bdd` | Tables et énumérations de la base PostgreSQL `aiops` |
| `aiops/donnees` | Import des tickets, contrôles, normalisation, rapport de qualité |
| `aiops/modele` | Cible, séparation chronologique, entraînement, évaluation, versions |
| `aiops/api` | API FastAPI (port 8000), documentation sur `/docs` |
| `aiops/temps_reel` | Calcul du risque des tickets reçus par Kafka |

Le modèle ne reçoit que les informations connues à l'ouverture d'un ticket.

## Installation

Python 3.12 ou plus récent :

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

## Base de données

La base est décrite par `docs/contrats/base-de-donnees.md` et créée **uniquement** par les migrations Alembic (`migrations/versions/`). Avec l'infrastructure démarrée (`infrastructure/README.md`) :

```bash
export POSTGRES_USER=aiops POSTGRES_PASSWORD=<mot de passe du .env> POSTGRES_HOST=localhost POSTGRES_PORT=5432
alembic upgrade head       # crée ou met à jour le schéma
alembic downgrade base     # retire tout le schéma
```

`AIOPS_DATABASE_URL` (par exemple `postgresql+psycopg://utilisateur:motdepasse@localhost:5432/aiops`) remplace les variables `POSTGRES_*`.

## Import des tickets

```bash
bash ../donnees/telecharger.sh                                   # jeu complet dans donnees/brutes/
python -m aiops.donnees.importer ../donnees/brutes/incident_event_log.csv --version-jeu uci-498-2019-07-14
```

L'import lit un fichier CSV ou JSON (50 Mo au plus) au format du journal d'événements (`donnees/README.md`) :

- chaque ligne lue est gardée telle quelle dans `tickets_bruts`, avec son motif si elle est écartée ;
- une ligne invalide (identifiant absent, date d'ouverture invalide, résolution avant l'ouverture, état ou priorité inconnus) est rejetée **sans interrompre l'import** ;
- une ligne strictement identique à une ligne déjà lue, ou un ticket déjà en base, est un doublon ;
- chaque ticket est reconstitué dans `tickets` : valeurs d'ouverture lues sur son **premier** événement, statut, résolution et SLA dépassé sur son **dernier** ;
- le rapport (lignes lues, acceptées, rejetées, doublons) est enregistré dans `imports`.

Un fichier sans l'une des colonnes obligatoires est refusé en entier (`COLONNE_MANQUANTE`).

Les valeurs sont normalisées à la reconstitution (canal, libellés, valeurs manquantes, durées de plus de 90 jours signalées comme aberrantes) selon les règles écrites dans `donnees/README.md`.

```bash
python -m aiops.donnees.qualite            # rapport de qualité du dernier import (JSON)
python -m aiops.donnees.qualite --import 3 # d'un import donné
```

## Entraînement du modèle

```bash
python -m aiops.modele.entrainer --mettre-en-service RANDOM_FOREST
```

Le jeu d'apprentissage est formé des tickets dont la cible est connue. Il est séparé **chronologiquement, avant toute préparation** : 80 % des tickets les plus anciens servent à apprendre, 20 % des plus récents à tester. Trois pipelines (préparation + modèle) sont ajustés sur l'apprentissage seulement, puis mesurés sur **le même jeu de test**. Chacun est sauvegardé dans `artefacts/<version>/modele.joblib` et enregistré dans la table `modeles`, avec ses variables, ses paramètres (graine 42) et ses métriques.

Variables d'entrée, toutes connues à l'ouverture : priorité, catégorie, sous-catégorie, groupe, canal, date d'ouverture (heure et jour de la semaine calculés dans le pipeline).

### Résultats mesurés (jeu complet)

Apprentissage : 19 934 tickets (29/02/2016 → 11/05/2016, 40,0 % de SLA dépassés). Test : 4 984 tickets (11/05/2016 → 16/02/2017, 23,0 % de SLA dépassés). Mesures sur la classe « SLA dépassé », seuil de décision 0,5 :

| Modèle | Precision | Recall | F1 | PR-AUC | Vrais positifs | Faux positifs | Vrais négatifs | Faux négatifs |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Baseline (classe la plus fréquente) | 0,000 | 0,000 | 0,000 | 0,230 | 0 | 0 | 3 837 | 1 147 |
| Régression logistique | 0,446 | 0,706 | 0,547 | 0,545 | 810 | 1 007 | 2 830 | 337 |
| Random Forest | 0,434 | 0,745 | 0,549 | 0,550 | 855 | 1 113 | 2 724 | 292 |

Lecture : les deux modèles détectent environ 7 dépassements de SLA sur 10 (recall), au prix d'une fausse alerte sur deux environ (precision). La baseline, qui prédit toujours « respecté », n'en détecte aucun. Les deux modèles sont très proches ; la Random Forest est mise en service (F1 et PR-AUC un peu meilleurs). Ces résultats sont ceux mesurés, sans objectif fixé à l'avance ; le taux de dépassement plus faible de la période de test (23 % contre 40 %) limite la precision.

### Facteurs de risque

**Importance de chaque variable** : baisse de la PR-AUC sur le jeu de test quand on mélange ses valeurs (importance par permutation, 5 répétitions, graine 42). Elle est enregistrée avec chaque version, dans `metriques.importance_variables`.

| Variable | Régression logistique | Random Forest |
| --- | --- | --- |
| Groupe de support | 0,170 | 0,204 |
| Priorité | 0,110 | 0,081 |
| Catégorie | 0,044 | 0,038 |
| Sous-catégorie | 0,026 | 0,014 |
| Heure et jour d'ouverture | 0,009 | 0,013 |
| Canal | 0,000 | −0,001 |

Le groupe qui reçoit le ticket à l'ouverture et sa priorité expliquent l'essentiel du risque ; le canal n'apporte rien (99 % des tickets arrivent par téléphone).

**Facteurs d'une prédiction** (`aiops.modele.explication.facteurs`) : pour chaque variable, écart entre la probabilité du ticket et sa probabilité quand cette variable est remplacée par « manquant » ; les trois plus forts sont rendus au format `FacteurRisque` du contrat de l'API.

### Classes de risque

La probabilité est traduite en classe : **élevé** au-dessus du seuil élevé, **moyen** entre les deux seuils, **faible** en dessous. Les seuils sont choisis sur une période de validation (les 20 % les plus récents de l'apprentissage, le modèle étant réentraîné sur le reste) : le seuil élevé donne le meilleur F1, le seuil moyen détecte encore 90 % des dépassements. Ils sont installés dans les paramètres (`seuil_moyen`, `seuil_eleve`) à la mise en service du modèle ; l'administrateur peut les modifier.

Random Forest en service : seuil moyen **0,31**, seuil élevé **0,53**. Résultats sur le jeu de test :

| Classe | Tickets | SLA réellement dépassés |
| --- | --- | --- |
| Élevé | 1 702 | 46,2 % |
| Moyen | 2 067 | 14,0 % |
| Faible | 1 215 | 5,8 % |

Un ticket classé « élevé » dépasse son SLA 8 fois plus souvent qu'un ticket classé « faible ».

## API

```bash
uvicorn aiops.api.app:app --port 8000        # documentation interactive : http://localhost:8000/docs
```

### Connexion et droits

`POST /api/auth/jeton` avec `{ "identifiant", "mot_de_passe" }` rend un jeton JWT valable 8 heures, à envoyer dans l'en-tête `Authorization: Bearer <jeton>` ; seule `GET /api/sante` est publique. Chaque route vérifie le rôle (401 `NON_CONNECTE`, 403 `ACCES_REFUSE`) :

| Fonction | Agent | Responsable | Data scientist | Administrateur |
| --- | --- | --- | --- | --- |
| Tickets, indicateurs, prédictions, modèles (lecture) | oui | oui | oui | oui |
| Imports et qualité | | | oui | oui |
| Mettre un modèle en service | | | oui | |
| Lire les paramètres | | oui | oui | oui |
| Modifier les paramètres | | | | oui |

La migration `0003` crée un compte fictif par rôle (`agent`, `responsable`, `data-scientist`, `admin`) ; les mots de passe viennent des variables `AIOPS_MDP_AGENT`, `AIOPS_MDP_RESPONSABLE`, `AIOPS_MDP_DATA_SCIENTIST`, `AIOPS_MDP_ADMIN` (un rôle sans mot de passe défini n'a pas de compte ; relancer `alembic downgrade 0002 && alembic upgrade head` pour les changer). La base ne garde que l'empreinte bcrypt. La clé de signature vient de `AIOPS_CLE_JETON` : sans elle, la connexion est refusée (503).

Contrat : `docs/contrats/openapi.yaml`. Toutes les erreurs ont le format `{ status, code, message, horodatage, details? }` ; une erreur interne rend 500 sans détail technique (identifiant de corrélation dans les journaux).

| Route | Rôle |
| --- | --- |
| `GET /api/sante` | État de l'API, de la base et du modèle en service (`DEGRADE` si la base ou le modèle manquent) |
| `POST /api/predictions` | Probabilité de dépassement, classe de risque, version du modèle, facteurs, avertissement ; la prédiction est enregistrée. Un champ postérieur à l'ouverture (`resolu_le`, `statut`…) → 422 `CHAMP_INTERDIT` ; sans modèle en service → 503 `AUCUN_MODELE_EN_SERVICE` |
| `GET /api/predictions` | Dernières prédictions (filtre `origine`, `limite`) |
| `GET /api/tickets` | Tickets filtrés (période d'ouverture `debut`/`fin`, `priorite`, `categorie`, `statut`, répétables) et paginés (`page`, `taille`), du plus récent au plus ancien |
| `GET /api/indicateurs` | Mêmes filtres, rappelés dans la réponse : volume (annulés exclus), backlog (NOUVEAU, EN_COURS, EN_ATTENTE), délai de résolution médian et moyen en heures (tickets résolus, durées aberrantes exclues), taux de respect et de dépassement du SLA en % et nombres de tickets dans et hors délai (tickets résolus dont le respect est connu), tickets à risque, répartitions, évolution par jour |
| `GET /api/predictions/a-risque` | Tickets ouverts dont la dernière prédiction est « élevé », du plus au moins menacé, paginés |
| `POST /api/imports` | Importer un fichier CSV ou JSON (50 Mo au plus, champ `fichier`, `version_jeu` facultatif) : rapport d'import (lignes lues, acceptées, rejetées, doublons), 201 |
| `GET /api/imports`, `GET /api/imports/{id}/rejets` | Imports du plus récent au plus ancien ; lignes rejetées d'un import avec leur motif |
| `GET /api/qualite` | Rapport de qualité du dernier import |
| `GET /api/modeles`, `GET /api/modeles/en-service` | Versions entraînées ; modèle en service avec ses variables et ses métriques mesurées sur le jeu de test (503 sans modèle) |
| `PATCH /api/modeles/{version}/mise-en-service` | Met une version en service (une seule à la fois) ; ses seuils deviennent les seuils en vigueur |
| `GET /api/parametres`, `PUT /api/parametres/{cle}` | `seuil_moyen`, `seuil_eleve` (entre 0 et 1, `seuil_moyen < seuil_eleve`), `rythme_simulateur_secondes` (entier de 1 à 60) ; valeur invalide → 422 |

Le calcul du risque est écrit une seule fois (`aiops.modele.en_service.calculer_risque`) et sert aussi au calcul en temps réel.

## Tests

```bash
ruff check .
AIOPS_DATABASE_URL=postgresql+psycopg://aiops:<mot de passe>@localhost:5432/aiops pytest -q
```

Les tests de base de données créent leur propre base temporaire sur ce serveur puis la suppriment : ils ne touchent jamais à la base `aiops`. Sans `AIOPS_DATABASE_URL`, ils sont sautés.
