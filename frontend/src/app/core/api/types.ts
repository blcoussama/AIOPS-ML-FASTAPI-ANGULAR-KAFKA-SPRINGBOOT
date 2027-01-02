// Types des réponses de l'API, identiques au contrat (docs/contrats/openapi.yaml).

export type Priorite = 'CRITIQUE' | 'HAUTE' | 'MOYENNE' | 'BASSE';
export type Statut = 'NOUVEAU' | 'EN_COURS' | 'EN_ATTENTE' | 'RESOLU' | 'FERME' | 'ANNULE';
export type ClasseRisque = 'FAIBLE' | 'MOYEN' | 'ELEVE';
export type OriginePrediction = 'DEMANDE' | 'TEMPS_REEL';

export interface Page<T> {
  elements: T[];
  page: number;
  taille: number;
  total: number;
}

export interface Sante {
  statut: 'OK' | 'DEGRADE';
  api: 'OK';
  base: 'OK' | 'INDISPONIBLE';
  modele_en_service: string | null;
}

export interface Ticket {
  numero: string;
  ouvert_le: string;
  resolu_le: string | null;
  priorite: Priorite;
  statut: Statut;
  categorie: string;
  sous_categorie: string | null;
  groupe: string | null;
  canal: string | null;
  delai_promis_minutes: number | null;
  duree_resolution_minutes: number | null;
  /** Résultat réel, jamais une prédiction. */
  sla_depasse: boolean | null;
}

/** Filtres communs aux tickets et aux indicateurs (dates au format AAAA-MM-JJ). */
export interface Filtres {
  debut?: string | null;
  fin?: string | null;
  priorite?: Priorite[];
  categorie?: string[];
  statut?: Statut[];
}

export interface Indicateurs {
  filtres: Required<Filtres>;
  volume: number;
  backlog: number;
  delai_resolution_heures: { mediane: number | null; moyenne: number | null };
  taux_respect_sla: number | null;
  taux_depassement: number | null;
  tickets_dans_delai: number;
  tickets_hors_delai: number;
  tickets_a_risque: number;
  repartitions: Record<string, Record<string, number>>;
  evolution: { date: string; volume: number }[];
}

export interface DemandePrediction {
  numero?: string | null;
  priorite: Priorite;
  categorie: string;
  sous_categorie?: string | null;
  groupe?: string | null;
  canal?: string | null;
  ouvert_le: string;
}

export interface FacteurRisque {
  variable: string;
  valeur: string | null;
  contribution: number;
}

export interface Prediction {
  numero: string | null;
  probabilite: number;
  classe_risque: ClasseRisque;
  version_modele: string;
  calculee_le: string;
  facteurs: FacteurRisque[];
  avertissement: string;
}

export interface PredictionEnregistree {
  id: number;
  numero: string | null;
  probabilite: number;
  classe_risque: ClasseRisque;
  version_modele: string;
  calculee_le: string;
  origine: OriginePrediction;
  entrees: Record<string, string | null>;
}

export interface Metriques {
  precision: number;
  recall: number;
  f1: number;
  pr_auc: number | null;
  matrice_confusion: {
    vrais_positifs: number;
    faux_positifs: number;
    vrais_negatifs: number;
    faux_negatifs: number;
  };
  tickets_test: number;
  [autre: string]: unknown;
}

export interface Modele {
  version: string;
  algorithme: 'BASELINE' | 'REGRESSION_LOGISTIQUE' | 'RANDOM_FOREST';
  entraine_le: string;
  version_jeu: string;
  variables: string[];
  parametres: Record<string, unknown>;
  metriques: Metriques;
  en_service: boolean;
}

export type CleParametre = 'seuil_moyen' | 'seuil_eleve' | 'rythme_simulateur_secondes';

export interface Parametre {
  cle: CleParametre;
  valeur: string;
  modifie_par: string | null;
  modifie_le: string | null;
}

export interface RapportImport {
  id: number;
  fichier: string;
  importe_le: string;
  importe_par: string | null;
  version_jeu: string | null;
  lignes_lues: number;
  lignes_acceptees: number;
  lignes_rejetees: number;
  doublons: number;
}

export interface LigneRejetee {
  numero_ligne: number;
  contenu: Record<string, unknown>;
  motif_rejet: string;
}

export interface RapportQualite {
  import_id: number;
  lignes: number;
  completude: Record<string, number>;
  doublons: number;
  valeurs_distinctes: Record<string, number>;
  repartitions: Record<string, Record<string, number>>;
  cible?: { tickets_avec_cible: number; taux_depassement: number | null };
  durees_aberrantes?: number;
  jeu_simule?: boolean;
}
