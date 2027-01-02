import { HttpContextToken } from '@angular/common/http';

/** À `true` pour une requête dont l'écran affiche lui-même l'erreur (connexion, formulaire). */
export const ERREUR_GEREE_PAR_L_ECRAN = new HttpContextToken<boolean>(() => false);
