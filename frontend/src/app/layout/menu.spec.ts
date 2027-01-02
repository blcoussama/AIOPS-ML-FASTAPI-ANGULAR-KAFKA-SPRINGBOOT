import { ECRANS } from '../app.routes';
import { Role } from '../core/auth/roles';
import { construireMenu } from './menu';

const liens = (roles: Role[]) =>
  construireMenu(ECRANS, roles).flatMap((rubrique) =>
    rubrique.entrees.map((entree) => entree.lien),
  );

const ECRANS_DE_TOUS = ['/', '/analyse', '/sla', '/predictions', '/flux'];

describe('construireMenu', () => {
  it.each<Role>(['AGENT', 'RESPONSABLE'])('construireMenu_pour%s_sansAdministration', (role) => {
    expect(liens([role])).toEqual(ECRANS_DE_TOUS);
  });

  it('construireMenu_pourDataScientist_ajouteQualite', () => {
    expect(liens(['DATA_SCIENTIST'])).toEqual([...ECRANS_DE_TOUS, '/qualite']);
  });

  it('construireMenu_pourAdministrateur_ajouteQualiteEtParametres', () => {
    expect(liens(['ADMIN'])).toEqual([...ECRANS_DE_TOUS, '/qualite', '/parametres']);
  });

  it('construireMenu_rubriqueSansEcranAutorise_absente', () => {
    expect(construireMenu(ECRANS, ['AGENT']).map((r) => r.rubrique)).toEqual([
      'Suivi',
      'Prédiction',
    ]);
  });
});
