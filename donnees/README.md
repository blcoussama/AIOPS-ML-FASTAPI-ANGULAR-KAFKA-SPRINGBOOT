# Données

## Le jeu retenu

| Élément | Valeur |
| --- | --- |
| Nom | *Incident management process enriched event log* |
| Source | UCI Machine Learning Repository, jeu n° 498 — https://archive.ics.uci.edu/dataset/498/incident+management+process+enriched+event+log |
| DOI | 10.24432/C57S4H |
| Auteurs | Claudio Amaral, Marcelo Fantinato, Sarajane Peres |
| Licence | Creative Commons Attribution 4.0 International (CC BY 4.0) : réutilisation et redistribution permises, en citant les auteurs et la source |
| Origine | Journal d'audit d'une instance ServiceNow d'une entreprise informatique, anonymisé par les auteurs (les personnes, groupes, lieux et catégories sont remplacés par des libellés numérotés : `Caller 2403`, `Group 56`, `Category 55`) |
| Version | Mise à jour du 14 juillet 2019 (dernière version publiée) |
| Téléchargé le | 2 janvier 2027 |
| Fichier | `incident_event_log.csv`, 46 212 397 octets, SHA-256 `fd184bbfd62329cfe093e99da2ea7071905f2ead91900b448eb2635870821bef` (archive : `6294e29a311647306bfdfc85783f7df66517c197b9cd49aa5ee36ba9c525d1d6`) |

```bash
bash donnees/telecharger.sh          # télécharge dans donnees/brutes/ et vérifie les deux empreintes
python donnees/analyser.py           # redonne les chiffres de ce document (pandas requis)
python donnees/analyser.py --exemple # régénère l'extrait versionné
```

- `brutes/` : le jeu complet (non versionné).
- `exemple/incident_event_log_extrait.csv` : tous les événements de 300 incidents tirés au hasard (graine 42), au format d'origine — 1 758 lignes. Versionné, pour les tests et la démonstration. Il ne contient que les libellés anonymisés de la source.

## Structure : un journal d'événements

Le fichier n'a pas une ligne par ticket mais **une ligne par mise à jour d'un ticket** : 141 712 événements pour 24 918 incidents (5,7 événements par incident en moyenne). Les lignes d'un même incident partagent le même `number` ; elles sont rangées par heure de mise à jour (`sys_updated_at`), puis par `sys_mod_count`. Le numéro de mise à jour seul n'est pas fiable : la source le réutilise pour 5 événements différents (par exemple `INC0000135`).

Deux règles en découlent, appliquées par l'import et par le modèle :

1. **Les informations connues à l'ouverture sont lues sur le premier événement de l'incident.** Plusieurs champs changent pendant la vie du ticket (le groupe d'affectation change pour 40,7 % des incidents) : lire le dernier événement ferait entrer dans le modèle des informations postérieures à l'ouverture.
2. **La cible est lue sur le dernier événement** (tous les incidents sont clos dans ce jeu).

Les valeurs manquantes sont notées `?` dans la source ; elles signifient « information inconnue ».

## La cible : SLA dépassé

Le jeu donne directement le respect du SLA : `made_sla` (`true` = SLA respecté), calculé par l'outil ITSM. **SLA dépassé = `made_sla` faux au dernier événement.**

- Cible connue pour les **24 918 incidents** ; **9 115 SLA dépassés (36,6 %)**, 15 803 respectés.
- `made_sla` vaut `true` au premier événement pour 24 917 incidents et bascule à `false` pendant la vie du ticket quand le délai est dépassé : c'est un **champ postérieur à l'ouverture**, jamais une variable d'entrée.
- Le **délai promis n'est pas fourni** par le jeu, et il ne se déduit pas d'une règle simple par priorité : un ticket de priorité modérée peut respecter son SLA après 700 heures et un autre le dépasser bien avant (l'outil compte sans doute des heures ouvrées et des pauses). La cible utilisée est donc celle calculée par l'outil ; `delai_promis_minutes` reste vide.

| Priorité (source) | Tickets | SLA dépassé | Durée médiane si respecté | Durée médiane si dépassé |
| --- | --- | --- | --- | --- |
| 1 - Critical | 270 | 98,1 % | 2,7 h | 89,5 h |
| 2 - High | 408 | 99,5 % | 0,7 h | 40,8 h |
| 3 - Moderate | 23 466 | 35,5 % | 1,1 h | 213,0 h |
| 4 - Low | 774 | 15,9 % | 1,0 h | 529,2 h |

Chiffres mesurés sur le jeu complet, au dernier événement. Les priorités critique et haute dépassent presque toujours leur SLA : le modèle l'apprendra ; les résultats par priorité seront publiés tels qu'ils sont mesurés.

## Les colonnes

**Connue à l'ouverture** : utilisable en entrée du modèle, lue sur le premier événement. **Postérieure** : interdite en entrée (règle 5.3-2). **Technique** : sert à reconstituer le ticket, jamais en entrée.

| Colonne | Contenu | Classement | Champ de la plateforme |
| --- | --- | --- | --- |
| `number` | Identifiant du ticket (`INC0000045`) | Technique | `numero` |
| `opened_at` | Date d'ouverture, `JJ/MM/AAAA HH:MM` | Connue à l'ouverture (heure et jour calculés) | `ouvert_le` |
| `priority` | `1 - Critical` à `4 - Low` | Connue à l'ouverture (change ensuite pour 1,5 %) | `priorite` |
| `impact`, `urgency` | `1 - High` à `3 - Low` | Connues à l'ouverture (changent pour 1,2 % et 1,1 %) | — (candidates, tâche 12) |
| `contact_type` | Phone, Self service, Email, IVR, Direct opening | Connue à l'ouverture | `canal` |
| `category`, `subcategory` | Catégories anonymisées (57 et 246 valeurs) | Connues à l'ouverture (changent pour 4,8 % et 7,1 %) | `categorie`, `sous_categorie` |
| `u_symptom` | Symptôme anonymisé (500 valeurs, 23 % manquants) | Connue à l'ouverture | — (candidate) |
| `location` | Lieu anonymisé (219 valeurs) | Connue à l'ouverture | — (candidate) |
| `assignment_group` | Groupe de support (69 valeurs, 3,6 % manquants au premier événement) | Connue à l'ouverture **au premier événement seulement** | `groupe` |
| `opened_by`, `caller_id`, `sys_created_by` | Pseudonymes de personnes | Connues à l'ouverture mais **non utilisées** (identifiants de personnes, 5 244 demandeurs) | — |
| `incident_state` | État à chaque événement (New, Active, Resolved, Closed…) | Postérieure | `statut` (dernier événement) |
| `made_sla` | SLA respecté | **Cible** (dernier événement) | `sla_depasse` = non `made_sla` |
| `resolved_at`, `closed_at` | Dates de résolution et de clôture | Postérieures | `resolu_le` (résolution) |
| `reassignment_count`, `reopen_count`, `sys_mod_count` | Nombres de réaffectations, réouvertures, mises à jour | Postérieures | — |
| `assigned_to`, `resolved_by`, `closed_code` | Technicien, auteur de la résolution, code de clôture | Postérieures | — |
| `knowledge`, `u_priority_confirmation`, `notify` | Base de connaissance utilisée, priorité confirmée, notification | Postérieures (renseignées pendant le traitement) | — |
| `problem_id`, `rfc`, `vendor`, `caused_by`, `cmdb_ci` | Liens vers un problème, un changement, un fournisseur, un équipement (98 à 100 % manquants) | Postérieures | — |
| `active`, `sys_created_at`, `sys_updated_by`, `sys_updated_at` | Champs techniques du journal | Technique | — |

## Résultat de l'import (jeu complet)

`python -m aiops.donnees.importer donnees/brutes/incident_event_log.csv --version-jeu uci-498-2019-07-14` (environ 2 minutes) :

| Mesure | Valeur |
| --- | --- |
| Lignes lues | 141 712 |
| Lignes acceptées | 141 707 |
| Lignes rejetées | 5 — « état inconnu (-100) » |
| Doublons (lignes strictement identiques) | 0 |
| Tickets reconstitués | 24 918, tous clos (statut FERME au dernier événement) |
| SLA dépassé | 9 115 (36,6 %) |
| Catégorie manquante au premier événement | 39 tickets, enregistrés avec la catégorie `inconnue` |
| Groupe manquant au premier événement | 906 tickets (3,6 %) |

## Règles de nettoyage (règles 5.1-5 à 5.1-7)

Appliquées à la reconstitution de chaque ticket (`backend/aiops/donnees/nettoyer.py`). La valeur d'origine de chaque champ transformé reste dans `tickets.valeurs_origine`.

| Champ | Règle |
| --- | --- |
| Priorité | `1 - Critical` → CRITIQUE, `2 - High` → HAUTE, `3 - Moderate` → MOYENNE, `4 - Low` → BASSE |
| Statut (dernier événement) | New → NOUVEAU ; Active → EN_COURS ; Awaiting User Info, Problem, Vendor, Evidence → EN_ATTENTE ; Resolved → RESOLU ; Closed → FERME ; Canceled → ANNULE ; toute autre valeur (`-100`) : ligne rejetée |
| Canal | Phone → `telephone`, Email → `email`, Self service → `libre_service`, IVR → `serveur_vocal`, Direct opening → `ouverture_directe` |
| Catégorie, sous-catégorie, groupe | Libellés gardés, espaces superflus retirés |
| Catégorie manquante | `inconnue` (la colonne est obligatoire) |
| Sous-catégorie, groupe, canal manquants | Laissés vides ; rien n'est inventé |
| Date de résolution manquante | Laissée vide ; ticket exclu des indicateurs de délai |
| Durée de résolution de plus de 90 jours | Aberrante : signalée (`duree_aberrante`), gardée telle quelle, exclue des indicateurs de délai ; la cible reste valable (fournie par l'outil) |

Le seuil de 90 jours (2 160 h) se situe au-delà du 99ᵉ centile des durées (environ 118 jours au 99ᵉ, 30 jours au 95ᵉ) ; il touche 335 tickets (1,4 %).

## Rapport de qualité (jeu complet)

`python -m aiops.donnees.qualite` (même contenu que `GET /api/qualite`) :

| Mesure | Valeur |
| --- | --- |
| Tickets | 24 918 |
| Complétude au premier événement | catégorie 99,8 % · sous-catégorie 99,7 % · groupe 96,4 % · canal 100 % · date de résolution 93,8 % · cible 100 % |
| Valeurs distinctes | priorité 4 · catégorie 58 (dont `inconnue`) · sous-catégorie 246 · groupe 69 · canal 5 |
| Priorité à l'ouverture | MOYENNE 23 681 · BASSE 741 · HAUTE 311 · CRITIQUE 185 |
| Canal | téléphone 24 684 · libre-service 161 · e-mail 61 · serveur vocal 9 · ouverture directe 3 |
| Cible | 24 918 tickets avec cible, 36,6 % de SLA dépassés |
| Durées aberrantes | 335 |
| Doublons | 0 |

La priorité à l'ouverture (premier événement) diffère un peu de la priorité finale du tableau plus haut : elle change après l'ouverture pour 1,5 % des tickets.

## Limites connues

- **Journal incomplet au début** : pour 1 819 incidents, le premier événement enregistré est déjà à l'état Resolved (et 6 503 à Active) ; leurs valeurs « à l'ouverture » peuvent déjà avoir changé. Ils sont gardés, et la limite est signalée dans les résultats.
- **1 556 incidents clos sans date de résolution** : leur cible est connue (`made_sla`), mais pas leur durée ; ils sont exclus des indicateurs de délai.
- **Pas de fuseau horaire** dans la source : les dates sont traitées comme des heures UTC (hypothèse, non validée).
- **Priorité très déséquilibrée** : 94 % des tickets sont de priorité modérée.
- **Une seule entreprise, un an** (29 février 2016 – 16 février 2017) : la séparation chronologique est possible, mais les résultats ne se généralisent pas à d'autres organisations.
- **Libellés anonymisés** : catégories et groupes n'ont pas de sens métier lisible (`Category 55`) ; l'interface les affiche tels quels.

## Citation

Amaral, C., Fantinato, M., & Peres, S. *Incident management process enriched event log* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C57S4H — licence CC BY 4.0.
