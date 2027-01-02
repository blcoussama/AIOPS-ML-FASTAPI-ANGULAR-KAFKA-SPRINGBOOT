import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, input, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { Router } from '@angular/router';
import { AuthService } from '../../core/auth/auth.service';
import { messageErreur } from '../../core/erreurs/message-erreur';

/** Écran de connexion : identifiant et mot de passe, puis retour à l'écran demandé. */
@Component({
  selector: 'app-connexion',
  imports: [
    ReactiveFormsModule,
    MatButtonModule,
    MatFormFieldModule,
    MatInputModule,
    MatProgressBarModule,
  ],
  template: `
    <main class="connexion">
      <form class="carte formulaire" [formGroup]="formulaire" (ngSubmit)="valider()">
        <h1>AIOps · Risque SLA</h1>
        <p class="discret">Prédiction du risque de dépassement SLA des tickets d'incidents.</p>
        <mat-form-field>
          <mat-label>Identifiant</mat-label>
          <input matInput formControlName="identifiant" autocomplete="username" required />
        </mat-form-field>
        <mat-form-field>
          <mat-label>Mot de passe</mat-label>
          <input
            matInput
            type="password"
            formControlName="motDePasse"
            autocomplete="current-password"
            required
          />
        </mat-form-field>
        @if (erreur()) {
          <p class="alerte" role="alert">{{ erreur() }}</p>
        }
        @if (enCours()) {
          <mat-progress-bar mode="indeterminate" aria-label="Connexion en cours" />
        }
        <button mat-flat-button type="submit" [disabled]="formulaire.invalid || enCours()">
          Se connecter
        </button>
      </form>
    </main>
  `,
  styles: `
    .connexion {
      display: flex;
      justify-content: center;
      padding: 10vh 16px;
    }
    form {
      max-width: 380px;
      width: 100%;
    }
  `,
})
export class Connexion {
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  /** Adresse à rouvrir après la connexion (paramètre ?retour=). */
  readonly retour = input<string>();
  protected readonly enCours = signal(false);
  protected readonly erreur = signal<string | null>(null);
  protected readonly formulaire = inject(FormBuilder).nonNullable.group({
    identifiant: ['', Validators.required],
    motDePasse: ['', Validators.required],
  });

  protected async valider(): Promise<void> {
    const { identifiant, motDePasse } = this.formulaire.getRawValue();
    this.enCours.set(true);
    this.erreur.set(null);
    try {
      await this.auth.connecter(identifiant.trim(), motDePasse);
      const retour = this.retour();
      await this.router.navigateByUrl(
        retour?.startsWith('/') && retour !== '/connexion' ? retour : '/',
      );
    } catch (e) {
      this.erreur.set(e instanceof HttpErrorResponse ? messageErreur(e) : 'Connexion impossible.');
    } finally {
      this.enCours.set(false);
    }
  }
}
