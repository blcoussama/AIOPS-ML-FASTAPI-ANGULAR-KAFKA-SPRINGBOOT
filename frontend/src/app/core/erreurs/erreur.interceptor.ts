import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { MatSnackBar } from '@angular/material/snack-bar';
import { Router } from '@angular/router';
import { catchError, throwError } from 'rxjs';
import { AuthService } from '../auth/auth.service';
import { ERREUR_GEREE_PAR_L_ECRAN } from './contexte';
import { messageErreur } from './message-erreur';

const DUREE_AFFICHAGE_MS = 6000;

/**
 * Message clair en français pour toute erreur HTTP, puis erreur transmise à l'appelant.
 * Jeton expiré ou refusé (401) : retour à l'écran de connexion, l'écran demandé est rouvert ensuite.
 */
export const erreurInterceptor: HttpInterceptorFn = (req, next) => {
  const snackBar = inject(MatSnackBar);
  const auth = inject(AuthService);
  const router = inject(Router);

  return next(req).pipe(
    catchError((erreur: unknown) => {
      if (erreur instanceof HttpErrorResponse && !req.context.get(ERREUR_GEREE_PAR_L_ECRAN)) {
        snackBar.open(messageErreur(erreur), 'Fermer', { duration: DUREE_AFFICHAGE_MS });
        if (erreur.status === 401) {
          void auth.deconnecter(router.url);
        }
      }
      return throwError(() => erreur);
    }),
  );
};
