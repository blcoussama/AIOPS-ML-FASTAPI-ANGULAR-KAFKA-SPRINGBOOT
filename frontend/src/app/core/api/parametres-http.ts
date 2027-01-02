import { HttpParams } from '@angular/common/http';

type Valeur = string | number | boolean | null | undefined | readonly (string | number)[];

/** Paramètres d'adresse : valeurs vides omises, listes répétées (?priorite=HAUTE&priorite=BASSE). */
export function parametresHttp(valeurs: Record<string, Valeur>): HttpParams {
  let params = new HttpParams();
  for (const [cle, valeur] of Object.entries(valeurs)) {
    if (Array.isArray(valeur)) {
      valeur.forEach((element) => (params = params.append(cle, String(element))));
    } else if (valeur !== null && valeur !== undefined && valeur !== '') {
      params = params.set(cle, String(valeur));
    }
  }
  return params;
}
