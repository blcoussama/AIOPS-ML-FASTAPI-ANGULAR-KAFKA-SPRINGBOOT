import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { environment } from '../../../environments/environment';
import { Indicateurs } from '../../core/api/types';
import { PRIORITES, LIBELLES_PRIORITE } from '../../shared/libelles';
import { Sla } from '../sla/sla';
import { VueGenerale, repartition } from './vue-generale';

const API = environment.apiUrl;

export const INDICATEURS: Indicateurs = {
  filtres: { debut: null, fin: null, priorite: [], categorie: [], statut: [] },
  volume: 24918,
  backlog: 3,
  delai_resolution_heures: { mediane: 20.88, moyenne: 125.14 },
  taux_respect_sla: 61.8,
  taux_depassement: 38.2,
  tickets_dans_delai: 15000,
  tickets_hors_delai: 9300,
  tickets_a_risque: 12,
  repartitions: {
    priorite: { MOYENNE: 20000, HAUTE: 4000, CRITIQUE: 918 },
    statut: { FERME: 24915, EN_COURS: 3 },
  },
  evolution: [
    { date: '2016-03-01', volume: 10 },
    { date: '2017-02-19', volume: 5 },
  ],
};

function configurer() {
  TestBed.configureTestingModule({
    providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
  });
  return TestBed.inject(HttpTestingController);
}

const texte = (element: HTMLElement) => element.textContent?.replace(/\s+/g, ' ') ?? '';

describe('repartition', () => {
  it('repartition_ordreMetierEtValeursAbsentesOmises', () => {
    expect(repartition({ BASSE: 2, CRITIQUE: 5 }, PRIORITES, LIBELLES_PRIORITE)).toEqual({
      categories: ['Critique', 'Basse'],
      valeurs: [5, 2],
    });
  });
});

describe('VueGenerale', () => {
  it('vueGenerale_afficheIndicateursAvecUnitesDefinitionsEtVersionDuModele', async () => {
    const backend = configurer();
    const fixture = TestBed.createComponent(VueGenerale);
    fixture.detectChanges();
    backend.expectOne(`${API}/indicateurs`).flush(INDICATEURS);
    backend
      .expectOne(`${API}/sante`)
      .flush({ statut: 'OK', api: 'OK', base: 'OK', modele_en_service: 'rf-v4' });
    await fixture.whenStable();
    fixture.detectChanges();
    const contenu = texte(fixture.nativeElement);
    expect(contenu).toContain('24 918 tickets');
    expect(contenu).toContain('61,8 %');
    expect(contenu).toContain('20,9 heures');
    expect(contenu).toContain('Tickets à risque élevé');
    expect(contenu).toContain('pas un résultat réel');
    expect(contenu).toContain('rf-v4');
    expect(contenu).toContain(
      'Période : toutes les dates (tickets ouverts du 1 mars 2016 au 19 février 2017)',
    );
    backend.verify();
  });

  it('vueGenerale_serviceIndisponible_annonceSansBloquer', async () => {
    const backend = configurer();
    const fixture = TestBed.createComponent(VueGenerale);
    fixture.detectChanges();
    backend
      .expectOne(`${API}/indicateurs`)
      .flush(null, { status: 503, statusText: 'Service Unavailable' });
    backend
      .expectOne(`${API}/sante`)
      .flush(null, { status: 503, statusText: 'Service Unavailable' });
    await fixture.whenStable();
    fixture.detectChanges();
    expect(texte(fixture.nativeElement)).toContain('momentanément indisponibles');
  });

  it('vueGenerale_aucunTicket_leDit', async () => {
    const backend = configurer();
    const fixture = TestBed.createComponent(VueGenerale);
    fixture.detectChanges();
    backend.expectOne(`${API}/indicateurs`).flush({ ...INDICATEURS, volume: 0 });
    backend
      .expectOne(`${API}/sante`)
      .flush({ statut: 'OK', api: 'OK', base: 'OK', modele_en_service: null });
    await fixture.whenStable();
    fixture.detectChanges();
    expect(texte(fixture.nativeElement)).toContain('Aucun ticket ne correspond aux filtres.');
  });
});

describe('Sla', () => {
  it('sla_unAppelParPrioriteEtTicketsDansEtHorsDelai', async () => {
    const backend = configurer();
    const fixture = TestBed.createComponent(Sla);
    fixture.detectChanges();
    const requetes = backend.match((r) => r.url === `${API}/indicateurs`);
    expect(requetes.map((r) => r.request.params.getAll('priorite'))).toEqual([
      null,
      ['CRITIQUE'],
      ['HAUTE'],
      ['MOYENNE'],
      ['BASSE'],
    ]);
    requetes[0].flush(INDICATEURS);
    requetes
      .slice(1)
      .forEach((r, n) =>
        r.flush({ ...INDICATEURS, volume: n === 3 ? 0 : 100, taux_depassement: 10 * (n + 1) }),
      );
    await fixture.whenStable();
    fixture.detectChanges();
    const contenu = texte(fixture.nativeElement);
    expect(contenu).toMatch(/Tickets dans le délai\s*15 000 tickets/);
    expect(contenu).toMatch(/Tickets hors délai\s*9 300 tickets/);
    expect(contenu).toContain('125,1 heures');
    // La priorité basse (aucun ticket) n'apparaît pas dans la comparaison
    const lignes = [...fixture.nativeElement.querySelectorAll('tbody tr')].map(
      (tr: HTMLTableRowElement) => tr.cells[0].textContent?.trim(),
    );
    expect(lignes).toEqual(['Critique', 'Haute', 'Moyenne']);
    backend.verify();
  });
});
