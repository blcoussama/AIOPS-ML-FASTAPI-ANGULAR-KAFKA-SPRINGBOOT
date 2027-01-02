import { HttpErrorResponse } from '@angular/common/http';

/** Corps d'erreur commun de l'API : { status, code, message, horodatage, details? }. */
export interface ErreurApi {
  status: number;
  code: string;
  message: string;
  horodatage: string;
  details?: Record<string, unknown>;
}

export const MESSAGES = {
  indisponible: 'Le service est momentanément indisponible. Réessayez dans quelques instants.',
  sessionExpiree: 'Votre session a expiré. Reconnectez-vous pour continuer.',
  accesRefuse: 'Accès refusé : votre rôle ne permet pas cette action.',
  inattendue: 'Une erreur inattendue est survenue.',
} as const;

/** Corps d'erreur de l'API, s'il en a la forme. */
export function corpsErreur(erreur: HttpErrorResponse): ErreurApi | null {
  const corps = erreur.error as Partial<ErreurApi> | null;
  return typeof corps?.code === 'string' && typeof corps.message === 'string'
    ? (corps as ErreurApi)
    : null;
}

/** Message en français à afficher pour une erreur HTTP. */
export function messageErreur(erreur: HttpErrorResponse): string {
  const corps = corpsErreur(erreur);
  if (erreur.status === 401 && corps?.code !== 'IDENTIFIANTS_INVALIDES') {
    return MESSAGES.sessionExpiree;
  }
  // Un 503 de l'API explique la cause (aucun modèle en service…) ; sans corps, le service ne répond pas
  if (corps && erreur.status !== 500) {
    return corps.message;
  }
  if ([0, 502, 503, 504].includes(erreur.status)) {
    return MESSAGES.indisponible;
  }
  return erreur.status === 403 ? MESSAGES.accesRefuse : MESSAGES.inattendue;
}
