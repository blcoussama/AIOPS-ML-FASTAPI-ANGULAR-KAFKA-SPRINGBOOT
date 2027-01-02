import { Component, computed, input } from '@angular/core';
import { Filtres } from '../core/api/types';
import { LIBELLES_PRIORITE, LIBELLES_STATUT } from './libelles';

const DATE = new Intl.DateTimeFormat('fr-FR', { dateStyle: 'long', timeZone: 'UTC' });
const date = (jour: string) => DATE.format(new Date(`${jour}T00:00:00Z`));

/** Texte de la période et des filtres actifs, affiché sur chaque vue (cahier des charges 7). */
export function decrireFiltres(
  filtres: Filtres,
  premierJour?: string,
  dernierJour?: string,
): string[] {
  const periode =
    filtres.debut || filtres.fin
      ? `Période : ${filtres.debut ? `du ${date(filtres.debut)}` : 'depuis le début'} ${
          filtres.fin ? `au ${date(filtres.fin)}` : "jusqu'à aujourd'hui"
        }`
      : premierJour && dernierJour
        ? `Période : toutes les dates (tickets ouverts du ${date(premierJour)} au ${date(dernierJour)})`
        : 'Période : toutes les dates';
  const liste = (libelle: string, valeurs: string[] | undefined) =>
    `${libelle} : ${valeurs?.length ? valeurs.join(', ') : 'toutes'}`;
  return [
    periode,
    liste(
      'Priorités',
      filtres.priorite?.map((p) => LIBELLES_PRIORITE[p]),
    ),
    liste('Catégories', filtres.categorie),
    liste(
      'Statuts',
      filtres.statut?.map((s) => LIBELLES_STATUT[s]),
    ),
  ];
}

@Component({
  selector: 'app-filtres-actifs',
  template: `<p class="filtres-actifs discret">{{ texte() }}</p>`,
  styles: `
    .filtres-actifs {
      margin: 0;
    }
  `,
})
export class FiltresActifs {
  readonly filtres = input.required<Filtres>();
  readonly premierJour = input<string>();
  readonly dernierJour = input<string>();
  protected readonly texte = computed(() =>
    decrireFiltres(this.filtres(), this.premierJour(), this.dernierJour()).join(' · '),
  );
}
