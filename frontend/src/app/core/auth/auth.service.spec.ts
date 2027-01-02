import { HttpClient, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { environment } from '../../../environments/environment';
import { AuthService, Jeton } from './auth.service';
import { jetonInterceptor } from './jeton.interceptor';

const API = environment.apiUrl;

const jeton = (expireDansMs: number): Jeton => ({
  jeton: 'abc.def.ghi',
  type: 'Bearer',
  expire_le: new Date(Date.now() + expireDansMs).toISOString(),
  identifiant: 'agent',
  role: 'AGENT',
});

describe('AuthService et jetonInterceptor', () => {
  let auth: AuthService;
  let http: HttpClient;
  let backend: HttpTestingController;

  beforeEach(() => {
    localStorage.clear();
    sessionStorage.clear();
    TestBed.configureTestingModule({
      providers: [
        provideRouter([{ path: 'connexion', children: [] }]),
        provideHttpClient(withInterceptors([jetonInterceptor])),
        provideHttpClientTesting(),
      ],
    });
    auth = TestBed.inject(AuthService);
    http = TestBed.inject(HttpClient);
    backend = TestBed.inject(HttpTestingController);
  });

  afterEach(() => backend.verify());

  async function connecter(expireDansMs = 8 * 3600_000) {
    const promesse = auth.connecter('agent', 'secret');
    const requete = backend.expectOne(`${API}/auth/jeton`);
    expect(requete.request.body).toEqual({ identifiant: 'agent', mot_de_passe: 'secret' });
    requete.flush(jeton(expireDansMs));
    await promesse;
  }

  it('connecter_gardeLeJetonEnMemoireSeulement', async () => {
    await connecter();
    expect(auth.estConnecte()).toBe(true);
    expect(auth.role()).toBe('AGENT');
    expect(auth.aUnDesRoles(['AGENT', 'ADMIN'])).toBe(true);
    expect(auth.aUnDesRoles(['ADMIN'])).toBe(false);
    expect(localStorage.length + sessionStorage.length).toBe(0);
  });

  it('jetonExpire_nEstPlusConnecte', async () => {
    await connecter(-1000);
    expect(auth.estConnecte()).toBe(false);
    expect(auth.jeton()).toBeNull();
  });

  it('intercepteur_ajouteLeJetonAuxAppelsDeLApiSeulement', async () => {
    await connecter();
    http.get(`${API}/tickets`).subscribe();
    expect(backend.expectOne(`${API}/tickets`).request.headers.get('Authorization')).toBe(
      'Bearer abc.def.ghi',
    );
    http.get('https://ailleurs.example/donnees').subscribe();
    expect(
      backend.expectOne('https://ailleurs.example/donnees').request.headers.has('Authorization'),
    ).toBe(false);
  });

  it('deconnecter_oublieLeJeton', async () => {
    await connecter();
    await auth.deconnecter();
    expect(auth.estConnecte()).toBe(false);
    http.get(`${API}/sante`).subscribe();
    expect(backend.expectOne(`${API}/sante`).request.headers.has('Authorization')).toBe(false);
  });
});
