import { HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { environment } from '../../../environments/environment';
import { AuthService } from './auth.service';

/** Ajoute `Authorization: Bearer <jeton>` aux appels de l'API, et seulement à eux. */
export const jetonInterceptor: HttpInterceptorFn = (req, next) => {
  const jeton = inject(AuthService).jeton();
  if (!jeton || !req.url.startsWith(environment.apiUrl)) {
    return next(req);
  }
  return next(req.clone({ setHeaders: { Authorization: `Bearer ${jeton}` } }));
};
