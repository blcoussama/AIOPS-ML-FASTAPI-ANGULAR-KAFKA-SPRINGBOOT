import { HttpClient, HttpContext, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { MatSnackBar } from '@angular/material/snack-bar';
import { provideRouter } from '@angular/router';
import { AuthService } from '../auth/auth.service';
import { ERREUR_GEREE_PAR_L_ECRAN } from './contexte';
import { erreurInterceptor } from './erreur.interceptor';
import { MESSAGES } from './message-erreur';

const URL = 'http://localhost:8000/api/tickets';

describe('erreurInterceptor', () => {
  let http: HttpClient;
  let backend: HttpTestingController;
  let snackBar: { open: ReturnType<typeof vi.fn> };
  let auth: { deconnecter: ReturnType<typeof vi.fn> };

  beforeEach(() => {
    snackBar = { open: vi.fn() };
    auth = { deconnecter: vi.fn().mockResolvedValue(true) };
    TestBed.configureTestingModule({
      providers: [
        provideRouter([]),
        provideHttpClient(withInterceptors([erreurInterceptor])),
        provideHttpClientTesting(),
        { provide: MatSnackBar, useValue: snackBar },
        { provide: AuthService, useValue: auth },
      ],
    });
    http = TestBed.inject(HttpClient);
    backend = TestBed.inject(HttpTestingController);
  });

  afterEach(() => backend.verify());

  it('erreur_serviceIndisponible_afficheMessageEtTransmet', () => {
    let recue = false;
    http.get(URL).subscribe({ error: () => (recue = true) });
    backend.expectOne(URL).flush(null, { status: 503, statusText: 'Service Unavailable' });
    expect(snackBar.open).toHaveBeenCalledWith(MESSAGES.indisponible, 'Fermer', { duration: 6000 });
    expect(recue).toBe(true);
    expect(auth.deconnecter).not.toHaveBeenCalled();
  });

  it('erreur_401_retourALaConnexion', () => {
    http.get(URL).subscribe({ error: () => undefined });
    backend
      .expectOne(URL)
      .flush({ code: 'NON_CONNECTE', message: 'x' }, { status: 401, statusText: 'x' });
    expect(snackBar.open).toHaveBeenCalledWith(MESSAGES.sessionExpiree, 'Fermer', {
      duration: 6000,
    });
    expect(auth.deconnecter).toHaveBeenCalled();
  });

  it('erreur_gereeParLEcran_aucunMessage', () => {
    http
      .get(URL, { context: new HttpContext().set(ERREUR_GEREE_PAR_L_ECRAN, true) })
      .subscribe({ error: () => undefined });
    backend.expectOne(URL).flush(null, { status: 503, statusText: 'x' });
    expect(snackBar.open).not.toHaveBeenCalled();
  });
});
