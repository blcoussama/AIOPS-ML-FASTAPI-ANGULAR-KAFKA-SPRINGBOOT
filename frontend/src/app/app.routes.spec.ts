import { Type } from '@angular/core';
import { ECRANS } from './app.routes';
import { EcranEnPreparation } from './features/ecran-en-preparation/ecran-en-preparation';
import { Sla } from './features/sla/sla';
import { VueGenerale } from './features/vue-generale/vue-generale';

/** Composant chargé par chaque adresse : un écran livré ne doit plus ouvrir l'écran provisoire. */
const ATTENDUS: Record<string, Type<unknown>> = {
  '': VueGenerale,
  sla: Sla,
};

describe('routes', () => {
  it.each(Object.entries(ATTENDUS))('route_%s_chargeSonEcran', async (adresse, composant) => {
    const route = ECRANS.find((r) => r.path === adresse)!;
    const charge = await (route.loadComponent as () => Promise<Type<unknown>>)();
    expect(charge).toBe(composant);
    expect(charge).not.toBe(EcranEnPreparation);
  });
});
