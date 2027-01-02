import { parametresHttp } from './parametres-http';

describe('parametresHttp', () => {
  it('parametresHttp_omettreLesValeursVides_etRepeterLesListes', () => {
    const params = parametresHttp({
      debut: '2016-03-01',
      fin: null,
      categorie: [],
      priorite: ['HAUTE', 'BASSE'],
      page: 2,
    });
    expect(params.toString()).toBe('debut=2016-03-01&priorite=HAUTE&priorite=BASSE&page=2');
  });
});
