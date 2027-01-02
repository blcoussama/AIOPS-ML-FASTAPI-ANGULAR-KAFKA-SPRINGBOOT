import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { AuthService } from './auth.service';
import { Role } from './roles';

/** Écrans de l'application : connexion obligatoire, sinon retour à l'écran de connexion. */
export const connexionGuard: CanActivateFn = (_route, etat) => {
  if (inject(AuthService).estConnecte()) {
    return true;
  }
  return inject(Router).createUrlTree(['/connexion'], { queryParams: { retour: etat.url } });
};

/**
 * Autorise l'écran si l'utilisateur a l'un des rôles de `data.roles` (absent : tout utilisateur
 * connecté) ; sinon, page « Accès refusé ». Le contrôle qui fait foi reste celui de l'API.
 */
export const roleGuard: CanActivateFn = (route) => {
  const roles = route.data['roles'] as readonly Role[] | undefined;
  if (!roles || inject(AuthService).aUnDesRoles(roles)) {
    return true;
  }
  return inject(Router).createUrlTree(['/acces-refuse']);
};
