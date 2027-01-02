# Interface web

Application Angular (composants standalone, Angular Material, Chart.js) qui n'appelle que l'API (`http://localhost:8000/api`, réglable dans `src/environments/environment.ts`). Port 4200.

## Lancement

```bash
npm ci
npx ng serve            # http://localhost:4200 (l'API doit tourner sur le port 8000)
npx ng build            # compilation de production dans dist/aiops-front/
npx ng test --watch=false
```

Image Docker : `docker build -t aiops-front .` (compilation puis nginx sur le port 4200, `nginx.conf`).

## Organisation

| Dossier | Contenu |
| --- | --- |
| `core/auth` | `AuthService` (connexion par `POST /api/auth/jeton`, jeton gardé **en mémoire seulement**, perdu à la fermeture de l'onglet), `jetonInterceptor` (ajoute `Authorization: Bearer` aux seuls appels de l'API), `connexionGuard`, `roleGuard`, rôles et libellés |
| `core/erreurs` | `erreurInterceptor` (message en français ; jeton expiré → retour à la connexion, puis à l'écran demandé), `messageErreur`, contexte `ERREUR_GEREE_PAR_L_ECRAN` |
| `core/api` | Types du contrat de l'API et un service par domaine (santé, tickets, indicateurs, prédictions, modèles, imports, paramètres) |
| `core/navigation` | Déclaration d'un écran : titre, rôles autorisés, entrée du menu |
| `layout/` | En-tête (utilisateur, rôle, déconnexion) et menu filtré par rôle |
| `shared/` | État de chargement commun, pages « Accès refusé » et « Page introuvable » |
| `features/` | Un dossier par écran |

## Écrans et rôles

| Adresse | Écran | Rôles |
| --- | --- | --- |
| `/connexion` | Connexion | tous |
| `/` | Vue générale | tous |
| `/analyse` | Analyse des incidents | tous |
| `/sla` | SLA et délais | tous |
| `/predictions` | Tickets à risque et prédiction d'un ticket | tous |
| `/flux` | Flux en direct | tous |
| `/qualite` | Qualité des données et modèle en service | data scientist, administrateur |
| `/parametres` | Seuils de risque et rythme du simulateur | administrateur |

Le menu et les gardes suivent ces rôles ; le contrôle qui fait foi est celui de l'API.
