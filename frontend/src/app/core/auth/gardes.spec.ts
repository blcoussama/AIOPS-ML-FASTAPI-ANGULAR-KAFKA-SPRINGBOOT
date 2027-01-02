import { TestBed } from '@angular/core/testing';
import {
  ActivatedRouteSnapshot,
  Router,
  RouterStateSnapshot,
  UrlTree,
  provideRouter,
} from '@angular/router';
import { AuthService } from './auth.service';
import { connexionGuard, roleGuard } from './gardes';
import { Role } from './roles';

function configurer(connecte: boolean, role: Role | null) {
  TestBed.configureTestingModule({
    providers: [
      provideRouter([]),
      {
        provide: AuthService,
        useValue: {
          estConnecte: () => connecte,
          aUnDesRoles: (roles: readonly Role[]) =>
            connecte && role !== null && roles.includes(role),
        },
      },
    ],
  });
}

const adresse = (resultat: unknown) => TestBed.inject(Router).serializeUrl(resultat as UrlTree);

describe('gardes', () => {
  it('connexionGuard_quandNonConnecte_redirigeVersConnexionAvecRetour', () => {
    configurer(false, null);
    const resultat = TestBed.runInInjectionContext(() =>
      connexionGuard({} as ActivatedRouteSnapshot, { url: '/sla' } as RouterStateSnapshot),
    );
    expect(adresse(resultat)).toBe('/connexion?retour=%2Fsla');
  });

  it('connexionGuard_quandConnecte_autorise', () => {
    configurer(true, 'AGENT');
    expect(
      TestBed.runInInjectionContext(() =>
        connexionGuard({} as ActivatedRouteSnapshot, { url: '/' } as RouterStateSnapshot),
      ),
    ).toBe(true);
  });

  const garde = (roles: readonly Role[] | undefined) =>
    TestBed.runInInjectionContext(() =>
      roleGuard(
        { data: roles ? { roles } : {} } as unknown as ActivatedRouteSnapshot,
        {} as RouterStateSnapshot,
      ),
    );

  it('roleGuard_ecranSansRoles_autorise', () => {
    configurer(true, 'AGENT');
    expect(garde(undefined)).toBe(true);
  });

  it('roleGuard_roleAutorise_autorise', () => {
    configurer(true, 'DATA_SCIENTIST');
    expect(garde(['DATA_SCIENTIST', 'ADMIN'])).toBe(true);
  });

  it('roleGuard_roleNonAutorise_redirigeVersAccesRefuse', () => {
    configurer(true, 'RESPONSABLE');
    expect(adresse(garde(['ADMIN']))).toBe('/acces-refuse');
  });
});
