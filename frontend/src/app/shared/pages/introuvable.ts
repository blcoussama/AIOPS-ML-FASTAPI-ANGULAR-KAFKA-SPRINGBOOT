import { Component } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { RouterLink } from '@angular/router';

/** Adresse inconnue. */
@Component({
  selector: 'app-introuvable',
  imports: [MatButtonModule, MatIconModule, RouterLink],
  template: `
    <section class="page-vide">
      <mat-icon aria-hidden="true">search_off</mat-icon>
      <h1>Page introuvable</h1>
      <p>Cette adresse ne correspond à aucun écran.</p>
      <a mat-flat-button routerLink="/">Retour à la vue générale</a>
    </section>
  `,
  styleUrl: './page-vide.scss',
})
export class Introuvable {}
