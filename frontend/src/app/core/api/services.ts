import { HttpClient, HttpContext } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { ERREUR_GEREE_PAR_L_ECRAN } from '../erreurs/contexte';
import { parametresHttp } from './parametres-http';
import {
  CleParametre,
  DemandePrediction,
  Filtres,
  Indicateurs,
  LigneRejetee,
  Modele,
  OriginePrediction,
  Page,
  Parametre,
  Prediction,
  PredictionEnregistree,
  RapportImport,
  RapportQualite,
  Sante,
  Ticket,
} from './types';

// Un service par domaine de l'API (conception 9.1).
const API = environment.apiUrl;

@Injectable({ providedIn: 'root' })
export class SanteService {
  private readonly http = inject(HttpClient);
  lire(): Observable<Sante> {
    return this.http.get<Sante>(`${API}/sante`);
  }
}

@Injectable({ providedIn: 'root' })
export class TicketService {
  private readonly http = inject(HttpClient);
  lister(filtres: Filtres, page = 1, taille = 20): Observable<Page<Ticket>> {
    return this.http.get<Page<Ticket>>(`${API}/tickets`, {
      params: parametresHttp({ ...filtres, page, taille }),
    });
  }
}

@Injectable({ providedIn: 'root' })
export class IndicateurService {
  private readonly http = inject(HttpClient);
  lire(filtres: Filtres): Observable<Indicateurs> {
    return this.http.get<Indicateurs>(`${API}/indicateurs`, {
      params: parametresHttp({ ...filtres }),
    });
  }
}

@Injectable({ providedIn: 'root' })
export class PredictionService {
  private readonly http = inject(HttpClient);
  /** L'écran affiche lui-même l'erreur (champ refusé, aucun modèle en service). */
  predire(demande: DemandePrediction): Observable<Prediction> {
    return this.http.post<Prediction>(`${API}/predictions`, demande, {
      context: new HttpContext().set(ERREUR_GEREE_PAR_L_ECRAN, true),
    });
  }
  dernieres(origine?: OriginePrediction, limite = 50): Observable<PredictionEnregistree[]> {
    return this.http.get<PredictionEnregistree[]>(`${API}/predictions`, {
      params: parametresHttp({ origine, limite }),
    });
  }
  aRisque(filtres: Filtres, page = 1, taille = 20): Observable<Page<PredictionEnregistree>> {
    return this.http.get<Page<PredictionEnregistree>>(`${API}/predictions/a-risque`, {
      params: parametresHttp({
        priorite: filtres.priorite,
        categorie: filtres.categorie,
        page,
        taille,
      }),
    });
  }
}

@Injectable({ providedIn: 'root' })
export class ModeleService {
  private readonly http = inject(HttpClient);
  lister(): Observable<Modele[]> {
    return this.http.get<Modele[]>(`${API}/modeles`);
  }
  /** 503 AUCUN_MODELE_EN_SERVICE : l'écran l'annonce lui-même. */
  enService(): Observable<Modele> {
    return this.http.get<Modele>(`${API}/modeles/en-service`, {
      context: new HttpContext().set(ERREUR_GEREE_PAR_L_ECRAN, true),
    });
  }
  mettreEnService(version: string): Observable<Modele> {
    return this.http.patch<Modele>(
      `${API}/modeles/${encodeURIComponent(version)}/mise-en-service`,
      {},
    );
  }
}

@Injectable({ providedIn: 'root' })
export class ImportService {
  private readonly http = inject(HttpClient);
  importer(fichier: File, versionJeu?: string): Observable<RapportImport> {
    const corps = new FormData();
    corps.append('fichier', fichier);
    if (versionJeu) {
      corps.append('version_jeu', versionJeu);
    }
    return this.http.post<RapportImport>(`${API}/imports`, corps);
  }
  lister(page = 1, taille = 20): Observable<Page<RapportImport>> {
    return this.http.get<Page<RapportImport>>(`${API}/imports`, {
      params: parametresHttp({ page, taille }),
    });
  }
  rejets(id: number, page = 1, taille = 20): Observable<Page<LigneRejetee>> {
    return this.http.get<Page<LigneRejetee>>(`${API}/imports/${id}/rejets`, {
      params: parametresHttp({ page, taille }),
    });
  }
  /** 404 AUCUN_IMPORT : l'écran l'annonce lui-même. */
  qualite(): Observable<RapportQualite> {
    return this.http.get<RapportQualite>(`${API}/qualite`, {
      context: new HttpContext().set(ERREUR_GEREE_PAR_L_ECRAN, true),
    });
  }
}

@Injectable({ providedIn: 'root' })
export class ParametreService {
  private readonly http = inject(HttpClient);
  lister(): Observable<Parametre[]> {
    return this.http.get<Parametre[]>(`${API}/parametres`);
  }
  modifier(cle: CleParametre, valeur: string): Observable<Parametre> {
    return this.http.put<Parametre>(`${API}/parametres/${cle}`, { valeur });
  }
}
