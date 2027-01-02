import { HttpErrorResponse } from '@angular/common/http';
import { MESSAGES, messageErreur } from './message-erreur';

const erreur = (status: number, error: unknown = null) => new HttpErrorResponse({ status, error });
const corpsApi = (status: number, code: string, message: string) => ({
  status,
  code,
  message,
  horodatage: '2027-01-02T10:00:00Z',
});

describe('messageErreur', () => {
  it.each([0, 502, 503, 504])('messageErreur_statut%iSansCorps_serviceIndisponible', (status) => {
    expect(messageErreur(erreur(status))).toBe(MESSAGES.indisponible);
  });

  it('messageErreur_503AvecCorps_afficheLaCause', () => {
    const message = "Aucun modèle n'est en service : la prédiction est impossible.";
    expect(messageErreur(erreur(503, corpsApi(503, 'AUCUN_MODELE_EN_SERVICE', message)))).toBe(
      message,
    );
  });

  it('messageErreur_401_sessionExpiree', () => {
    expect(messageErreur(erreur(401, corpsApi(401, 'NON_CONNECTE', 'Connexion requise.')))).toBe(
      MESSAGES.sessionExpiree,
    );
  });

  it('messageErreur_identifiantsInvalides_messageDeLApi', () => {
    const message = 'Identifiant ou mot de passe incorrect.';
    expect(messageErreur(erreur(401, corpsApi(401, 'IDENTIFIANTS_INVALIDES', message)))).toBe(
      message,
    );
  });

  it('messageErreur_422_messageDeLApi', () => {
    const message = "Champ(s) non connu(s) à l'ouverture d'un ticket : resolu_le.";
    expect(messageErreur(erreur(422, corpsApi(422, 'CHAMP_INTERDIT', message)))).toBe(message);
  });

  it('messageErreur_500_sansDetailTechnique', () => {
    expect(
      messageErreur(erreur(500, corpsApi(500, 'ERREUR_INTERNE', 'Erreur interne du serveur.'))),
    ).toBe(MESSAGES.inattendue);
  });

  it('messageErreur_403SansCorps_accesRefuse', () => {
    expect(messageErreur(erreur(403))).toBe(MESSAGES.accesRefuse);
  });
});
