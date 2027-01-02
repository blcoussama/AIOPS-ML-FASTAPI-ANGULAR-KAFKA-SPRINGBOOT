import { Component, computed, inject, signal } from '@angular/core';
import { rxResource } from '@angular/core/rxjs-interop';
import { forkJoin, map } from 'rxjs';
import { IndicateurService } from '../../core/api/services';
import { Filtres, Indicateurs, Priorite } from '../../core/api/types';
import { Etat } from '../../shared/etat';
import { FiltresActifs } from '../../shared/filtres-actifs';
import { Graphique } from '../../shared/graphique';
import { Indicateur } from '../../shared/indicateur';
import { DEFINITIONS, LIBELLES_PRIORITE, PRIORITES, decimal, nombre } from '../../shared/libelles';

interface LignePriorite {
  priorite: Priorite;
  indicateurs: Indicateurs;
}

/** SLA et délais (IU-02, IU-03) : tickets dans et hors délai, délais médian et moyen, comparaison par priorité. */
@Component({
  selector: 'app-sla',
  imports: [Etat, FiltresActifs, Graphique, Indicateur],
  template: `
    <section class="page">
      <h1>SLA et délais</h1>
      <app-etat
        [lecture]="global"
        [vide]="
          global.hasValue() &&
          global.value().volume === 0 &&
          'Aucun ticket ne correspond aux filtres.'
        "
      >
        <ng-template>
          @let i = global.value()!;
          <app-filtres-actifs
            [filtres]="i.filtres"
            [premierJour]="i.evolution[0]?.date"
            [dernierJour]="i.evolution[i.evolution.length - 1]?.date"
          />
          <div class="grille">
            <app-indicateur
              libelle="Tickets dans le délai"
              [valeur]="nombre(i.tickets_dans_delai)"
              unite="tickets"
              [definition]="def.dansDelai"
            />
            <app-indicateur
              libelle="Tickets hors délai"
              [valeur]="nombre(i.tickets_hors_delai)"
              unite="tickets"
              [definition]="def.horsDelai"
            />
            <app-indicateur
              libelle="Taux de respect du SLA"
              [valeur]="decimal(i.taux_respect_sla)"
              unite="%"
              [definition]="def.respect"
            />
            <app-indicateur
              libelle="Taux de dépassement"
              [valeur]="decimal(i.taux_depassement)"
              unite="%"
              [definition]="def.depassement"
            />
            <app-indicateur
              libelle="Délai médian de résolution"
              [valeur]="decimal(i.delai_resolution_heures.mediane)"
              unite="heures"
              [definition]="def.delaiMedian"
            />
            <app-indicateur
              libelle="Délai moyen de résolution"
              [valeur]="decimal(i.delai_resolution_heures.moyenne)"
              unite="heures"
              [definition]="def.delaiMoyen"
            />
          </div>
        </ng-template>
      </app-etat>

      <div class="carte">
        <h2>Quelle priorité respecte le moins son SLA ?</h2>
        <app-etat
          [lecture]="parPriorite"
          [vide]="
            parPriorite.hasValue() &&
            !parPriorite.value().length &&
            'Aucun ticket ne correspond aux filtres.'
          "
        >
          <ng-template>
            <app-graphique
              [categories]="libellesPriorites()"
              [series]="[{ libelle: 'Taux de dépassement (%)', valeurs: depassements() }]"
              [format]="pourcentage"
              description="Taux de dépassement du SLA par priorité, en pourcentage"
            />
            <div class="defilement">
              <table class="tableau">
                <thead>
                  <tr>
                    <th>Priorité</th>
                    <th class="nombre">Tickets</th>
                    <th class="nombre">Dans le délai</th>
                    <th class="nombre">Hors délai</th>
                    <th class="nombre">Respect du SLA (%)</th>
                    <th class="nombre">Délai médian (h)</th>
                    <th class="nombre">Délai moyen (h)</th>
                  </tr>
                </thead>
                <tbody>
                  @for (ligne of parPriorite.value(); track ligne.priorite) {
                    <tr>
                      <td>{{ libelles[ligne.priorite] }}</td>
                      <td class="nombre">{{ nombre(ligne.indicateurs.volume) }}</td>
                      <td class="nombre">{{ nombre(ligne.indicateurs.tickets_dans_delai) }}</td>
                      <td class="nombre">{{ nombre(ligne.indicateurs.tickets_hors_delai) }}</td>
                      <td class="nombre">{{ decimal(ligne.indicateurs.taux_respect_sla) }}</td>
                      <td class="nombre">
                        {{ decimal(ligne.indicateurs.delai_resolution_heures.mediane) }}
                      </td>
                      <td class="nombre">
                        {{ decimal(ligne.indicateurs.delai_resolution_heures.moyenne) }}
                      </td>
                    </tr>
                  }
                </tbody>
              </table>
            </div>
          </ng-template>
        </app-etat>
      </div>
    </section>
  `,
})
export class Sla {
  private readonly service = inject(IndicateurService);
  protected readonly def = DEFINITIONS;
  protected readonly libelles = LIBELLES_PRIORITE;
  protected readonly nombre = nombre;
  protected readonly decimal = decimal;
  protected readonly pourcentage = (valeur: number) => `${decimal(valeur)} %`;
  readonly filtres = signal<Filtres>({});
  protected readonly global = rxResource({
    params: () => this.filtres(),
    stream: ({ params }) => this.service.lire(params),
  });
  /** Un appel par priorité (celles des filtres, sinon toutes) ; priorités sans ticket omises. */
  protected readonly parPriorite = rxResource({
    params: () => this.filtres(),
    stream: ({ params }) => {
      const priorites = params.priorite?.length
        ? PRIORITES.filter((p) => params.priorite!.includes(p))
        : PRIORITES;
      return forkJoin(priorites.map((p) => this.service.lire({ ...params, priorite: [p] }))).pipe(
        map((resultats) =>
          resultats
            .map((indicateurs, n): LignePriorite => ({ priorite: priorites[n], indicateurs }))
            .filter((ligne) => ligne.indicateurs.volume > 0),
        ),
      );
    },
  });
  protected readonly libellesPriorites = computed(() =>
    this.parPriorite.hasValue()
      ? this.parPriorite.value().map((l) => LIBELLES_PRIORITE[l.priorite])
      : [],
  );
  protected readonly depassements = computed(() =>
    this.parPriorite.hasValue()
      ? this.parPriorite.value().map((l) => l.indicateurs.taux_depassement ?? 0)
      : [],
  );
}
