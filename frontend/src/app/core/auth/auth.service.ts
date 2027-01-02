import { HttpClient, HttpContext } from '@angular/common/http';
import { Injectable, computed, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { firstValueFrom } from 'rxjs';
import { environment } from '../../../environments/environment';
import { ERREUR_GEREE_PAR_L_ECRAN } from '../erreurs/contexte';
import { Role } from './roles';

/** Réponse de POST /api/auth/jeton (contrat : schéma Jeton). */
export interface Jeton {
  jeton: string;
  type: 'Bearer';
  expire_le: string;
  identifiant: string;
  role: Role;
}

/**
 * Session de l'utilisateur. Le jeton est gardé en mémoire seulement (jamais dans le stockage du
 * navigateur) : il est perdu à la fermeture ou au rechargement de l'onglet (conception 8.1).
 */
@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly http = inject(HttpClient);
  private readonly router = inject(Router);
  private readonly session = signal<Jeton | null>(null);

  readonly identifiant = computed(() => this.session()?.identifiant ?? null);
  readonly role = computed(() => this.session()?.role ?? null);

  estConnecte(): boolean {
    const session = this.session();
    return session !== null && new Date(session.expire_le).getTime() > Date.now();
  }

  jeton(): string | null {
    return this.estConnecte() ? this.session()!.jeton : null;
  }

  aUnDesRoles(roles: readonly Role[]): boolean {
    const role = this.role();
    return this.estConnecte() && role !== null && roles.includes(role);
  }

  /** Demande un jeton à l'API ; l'écran de connexion affiche lui-même l'erreur. */
  async connecter(identifiant: string, motDePasse: string): Promise<void> {
    const jeton = await firstValueFrom(
      this.http.post<Jeton>(
        `${environment.apiUrl}/auth/jeton`,
        { identifiant, mot_de_passe: motDePasse },
        { context: new HttpContext().set(ERREUR_GEREE_PAR_L_ECRAN, true) },
      ),
    );
    this.session.set(jeton);
  }

  /** Oublie le jeton et revient à l'écran de connexion (avec l'adresse à rouvrir, si donnée). */
  deconnecter(retour?: string): Promise<boolean> {
    this.session.set(null);
    return this.router.navigate(['/connexion'], { queryParams: retour ? { retour } : {} });
  }
}
