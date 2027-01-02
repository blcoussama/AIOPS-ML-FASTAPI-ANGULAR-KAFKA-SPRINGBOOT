import { ApplicationConfig, LOCALE_ID, provideBrowserGlobalErrorListeners } from '@angular/core';
import { registerLocaleData } from '@angular/common';
import localeFr from '@angular/common/locales/fr';
import { provideHttpClient, withInterceptors } from '@angular/common/http';
import { provideRouter, withComponentInputBinding } from '@angular/router';
import { routes } from './app.routes';
import { jetonInterceptor } from './core/auth/jeton.interceptor';
import { erreurInterceptor } from './core/erreurs/erreur.interceptor';

registerLocaleData(localeFr);

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    { provide: LOCALE_ID, useValue: 'fr' },
    provideHttpClient(withInterceptors([jetonInterceptor, erreurInterceptor])),
    provideRouter(routes, withComponentInputBinding()),
  ],
};
