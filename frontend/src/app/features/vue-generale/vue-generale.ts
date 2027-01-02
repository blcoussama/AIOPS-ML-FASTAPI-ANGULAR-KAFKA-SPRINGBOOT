import { Component, computed, inject, signal } from '@angular/core';
import { rxResource } from '@angular/core/rxjs-interop';
import { MatButtonModule } from '@angular/material/button';
import { RouterLink } from '@angular/router';
import { IndicateurService, SanteService } from '../../core/api/services';
import { Filtres, Priorite, Statut } from '../../core/api/types';
import { Etat } from '../../shared/etat';
import { FiltresActifs } from '../../shared/filtres-actifs';
import { Graphique } from '../../shared/graphique';
import { Indicateur } from '../../shared/indicateur';
import {
  DEFINITIONS,
  LIBELLES_PRIORITE,
  LIBELLES_STATUT,
  PRIORITES,
  STATUTS,
  decimal,
  nombre,
} from '../../shared/libelles';

/** Vue générale (IU-01, IU-02, IU-03) : les indicateurs clés et les répartitions par priorité et par statut. */
@Component({
  selector: 'app-vue-generale',
  imports: [Etat, FiltresActifs, Graphique, Indicateur, MatButtonModule, RouterLink],
  template: `
    <section class="page">
      <div class="barre">
        <h1>Vue générale</h1>
        <a mat-stroked-button routerLink="/sla">SLA et délais</a>
      </div>
      <app-etat
        [lecture]="indicateurs"
        [vide]="
          indicateurs.hasValue() &&
          indicateurs.value().volume === 0 &&
          'Aucun ticket ne correspond aux filtres.'
        "
      >
        <ng-template>
          @let i = indicateurs.value()!;
          <app-filtres-actifs
            [filtres]="i.filtres"
            [premierJour]="i.evolution[0]?.date"
            [dernierJour]="i.evolution[i.evolution.length - 1]?.date"
          />
          <div class="grille">
            <app-indicateur
              libelle="Volume de tickets"
              [valeur]="nombre(i.volume)"
              unite="tickets"
              [definition]="def.volume"
            />
            <app-indicateur
              libelle="Tickets ouverts (backlog)"
              [valeur]="nombre(i.backlog)"
              unite="tickets"
              [definition]="def.backlog"
            />
            <app-indicateur
              libelle="Taux de respect du SLA"
              [valeur]="decimal(i.taux_respect_sla)"
              unite="%"
              [definition]="def.respect"
            />
            <app-indicateur
              libelle="Délai médian de résolution"
              [valeur]="decimal(i.delai_resolution_heures.mediane)"
              unite="heures"
              [definition]="def.delaiMedian"
            />
            <app-indicateur
              libelle="Tickets à risque élevé"
              [valeur]="nombre(i.tickets_a_risque)"
              unite="tickets"
              [prediction]="true"
              [definition]="def.aRisque + ' Modèle en service : ' + (modele() ?? 'aucun') + '.'"
            />
          </div>
          <div class="deux-colonnes">
            <div class="carte">
              <h2>Combien de tickets par priorité ?</h2>
              <app-graphique
                [categories]="priorites().categories"
                [series]="[{ libelle: 'Tickets', valeurs: priorites().valeurs }]"
                description="Nombre de tickets par priorité"
              />
              <table class="tableau">
                <tbody>
                  @for (c of priorites().categories; track c; let n = $index) {
                    <tr>
                      <td>{{ c }}</td>
                      <td class="nombre">{{ nombre(priorites().valeurs[n]) }}</td>
                    </tr>
                  }
                </tbody>
              </table>
            </div>
            <div class="carte">
              <h2>Combien de tickets par statut ?</h2>
              <app-graphique
                [categories]="statuts().categories"
                [series]="[{ libelle: 'Tickets', valeurs: statuts().valeurs }]"
                description="Nombre de tickets par statut"
              />
              <table class="tableau">
                <tbody>
                  @for (c of statuts().categories; track c; let n = $index) {
                    <tr>
                      <td>{{ c }}</td>
                      <td class="nombre">{{ nombre(statuts().valeurs[n]) }}</td>
                    </tr>
                  }
                </tbody>
              </table>
            </div>
          </div>
        </ng-template>
      </app-etat>
    </section>
  `,
})
export class VueGenerale {
  private readonly service = inject(IndicateurService);
  private readonly santeService = inject(SanteService);
  protected readonly def = DEFINITIONS;
  protected readonly nombre = nombre;
  protected readonly decimal = decimal;
  /** Filtres de la vue (reliés à l'adresse de la page par la barre de filtres). */
  readonly filtres = signal<Filtres>({});
  protected readonly indicateurs = rxResource({
    params: () => this.filtres(),
    stream: ({ params }) => this.service.lire(params),
  });
  private readonly sante = rxResource({ stream: () => this.santeService.lire() });
  protected readonly modele = computed(() =>
    this.sante.hasValue() ? this.sante.value().modele_en_service : null,
  );
  protected readonly priorites = computed(() =>
    repartition(
      this.indicateurs.hasValue() ? this.indicateurs.value().repartitions['priorite'] : {},
      PRIORITES,
      LIBELLES_PRIORITE,
    ),
  );
  protected readonly statuts = computed(() =>
    repartition(
      this.indicateurs.hasValue() ? this.indicateurs.value().repartitions['statut'] : {},
      STATUTS,
      LIBELLES_STATUT,
    ),
  );
}

/** Répartition dans l'ordre métier (priorités, statuts), valeurs absentes omises. */
export function repartition<T extends Priorite | Statut>(
  comptes: Record<string, number> | undefined,
  ordre: readonly T[],
  libelles: Record<T, string>,
): { categories: string[]; valeurs: number[] } {
  const presents = ordre.filter((cle) => (comptes?.[cle] ?? 0) > 0);
  return {
    categories: presents.map((cle) => libelles[cle]),
    valeurs: presents.map((cle) => comptes![cle]),
  };
}
