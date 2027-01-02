import { Routes } from '@angular/router';
import { connexionGuard, roleGuard } from './core/auth/gardes';
import { ecran } from './core/navigation/ecran';
import { MiseEnPage } from './layout/mise-en-page';

const enPreparation = () =>
  import('./features/ecran-en-preparation/ecran-en-preparation').then((m) => m.EcranEnPreparation);

// Écrans et rôles : cahier des charges 7 et 3.3, conception 9.2. Le contrôle qui fait foi est celui de l'API.
export const ECRANS: Routes = [
  ecran('', { titre: 'Vue générale', menu: { rubrique: 'Suivi', icone: 'dashboard' } }, () =>
    import('./features/vue-generale/vue-generale').then((m) => m.VueGenerale),
  ),
  ecran(
    'analyse',
    { titre: 'Analyse des incidents', menu: { rubrique: 'Suivi', icone: 'query_stats' } },
    enPreparation,
  ),
  ecran('sla', { titre: 'SLA et délais', menu: { rubrique: 'Suivi', icone: 'timer' } }, () =>
    import('./features/sla/sla').then((m) => m.Sla),
  ),
  ecran(
    'predictions',
    { titre: 'Prédictions', menu: { rubrique: 'Prédiction', icone: 'online_prediction' } },
    enPreparation,
  ),
  ecran(
    'flux',
    { titre: 'Flux en direct', menu: { rubrique: 'Prédiction', icone: 'stream' } },
    enPreparation,
  ),
  ecran(
    'qualite',
    {
      titre: 'Qualité et modèle',
      roles: ['DATA_SCIENTIST', 'ADMIN'],
      menu: { rubrique: 'Administration', icone: 'fact_check' },
    },
    enPreparation,
  ),
  ecran(
    'parametres',
    { titre: 'Paramètres', roles: ['ADMIN'], menu: { rubrique: 'Administration', icone: 'tune' } },
    enPreparation,
  ),
];

export const routes: Routes = [
  {
    path: 'connexion',
    title: 'Connexion – AIOps',
    loadComponent: () => import('./features/connexion/connexion').then((m) => m.Connexion),
  },
  {
    path: '',
    component: MiseEnPage,
    canActivate: [connexionGuard],
    canActivateChild: [roleGuard], // contrôle chaque écran enfant
    children: [
      ...ECRANS.map((route) =>
        route.path === '' ? { ...route, pathMatch: 'full' as const } : route,
      ),
      {
        path: 'acces-refuse',
        title: 'Accès refusé – AIOps',
        loadComponent: () => import('./shared/pages/acces-refuse').then((m) => m.AccesRefuse),
      },
      {
        path: '**',
        title: 'Page introuvable – AIOps',
        loadComponent: () => import('./shared/pages/introuvable').then((m) => m.Introuvable),
      },
    ],
  },
];
