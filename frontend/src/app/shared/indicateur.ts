import { Component, input } from '@angular/core';

/** Carte d'un indicateur : libellé, valeur, unité et définition (cahier des charges 7). */
@Component({
  selector: 'app-indicateur',
  template: `
    <div class="carte indicateur" [class.prediction]="prediction()">
      <span class="legende">{{ libelle() }}</span>
      <span class="valeur"
        >{{ valeur() }}
        @if (unite() && valeur() !== '—') {
          <span class="unite">{{ unite() }}</span>
        }
      </span>
      <span class="definition-courte">{{ definition() }}</span>
    </div>
  `,
  styles: `
    .unite {
      font: var(--mat-sys-title-medium);
      color: var(--mat-sys-on-surface-variant);
    }
    .definition-courte {
      color: var(--mat-sys-on-surface-variant);
      font: var(--mat-sys-body-small);
    }
    .prediction {
      border-style: dashed;
    }
  `,
})
export class Indicateur {
  readonly libelle = input.required<string>();
  readonly valeur = input.required<string>();
  readonly unite = input<string>('');
  readonly definition = input.required<string>();
  /** Valeur issue d'une prédiction du modèle : bordure en pointillés, jamais confondue avec un résultat réel. */
  readonly prediction = input(false);
}
