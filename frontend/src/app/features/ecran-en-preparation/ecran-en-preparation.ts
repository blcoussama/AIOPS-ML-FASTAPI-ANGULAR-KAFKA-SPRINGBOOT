import { Component, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute } from '@angular/router';
import { catchError, of } from 'rxjs';
import { SanteService } from '../../core/api/services';

/** Écran dont le contenu n'est pas encore livré : titre, rôle d'accès vérifié, état de l'API. */
@Component({
  selector: 'app-ecran-en-preparation',
  template: `
    <section class="page">
      <h1>{{ titre }}</h1>
      <p class="message">Cet écran est en cours de réalisation.</p>
      <dl class="definition carte">
        <dt>API</dt>
        <dd>{{ sante()?.api ?? 'injoignable' }}</dd>
        <dt>Base de données</dt>
        <dd>{{ sante()?.base ?? '—' }}</dd>
        <dt>Modèle en service</dt>
        <dd>{{ sante()?.modele_en_service ?? 'aucun' }}</dd>
      </dl>
    </section>
  `,
})
export class EcranEnPreparation {
  protected readonly titre = inject(ActivatedRoute).snapshot.data['titre'] as string;
  protected readonly sante = toSignal(
    inject(SanteService)
      .lire()
      .pipe(catchError(() => of(null))),
  );
}
