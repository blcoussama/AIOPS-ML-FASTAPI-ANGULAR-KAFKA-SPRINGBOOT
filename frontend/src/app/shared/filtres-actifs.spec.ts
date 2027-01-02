import { decrireFiltres } from './filtres-actifs';

describe('decrireFiltres', () => {
  it('decrireFiltres_sansFiltre_donneLaPeriodeDesDonnees', () => {
    expect(decrireFiltres({}, '2016-03-01', '2017-02-19')).toEqual([
      'Période : toutes les dates (tickets ouverts du 1 mars 2016 au 19 février 2017)',
      'Priorités : toutes',
      'Catégories : toutes',
      'Statuts : toutes',
    ]);
  });

  it('decrireFiltres_avecFiltres_lesRappelle', () => {
    const texte = decrireFiltres({
      debut: '2016-03-01',
      priorite: ['CRITIQUE', 'HAUTE'],
      statut: ['FERME'],
    });
    expect(texte[0]).toBe("Période : du 1 mars 2016 jusqu'à aujourd'hui");
    expect(texte[1]).toBe('Priorités : Critique, Haute');
    expect(texte[3]).toBe('Statuts : Fermé');
  });
});
