import { ClasseRisque, Priorite, Statut } from '../core/api/types';

export const PRIORITES: readonly Priorite[] = ['CRITIQUE', 'HAUTE', 'MOYENNE', 'BASSE'];
export const STATUTS: readonly Statut[] = [
  'NOUVEAU',
  'EN_COURS',
  'EN_ATTENTE',
  'RESOLU',
  'FERME',
  'ANNULE',
];

export const LIBELLES_PRIORITE: Record<Priorite, string> = {
  CRITIQUE: 'Critique',
  HAUTE: 'Haute',
  MOYENNE: 'Moyenne',
  BASSE: 'Basse',
};

export const LIBELLES_STATUT: Record<Statut, string> = {
  NOUVEAU: 'Nouveau',
  EN_COURS: 'En cours',
  EN_ATTENTE: 'En attente',
  RESOLU: 'Résolu',
  FERME: 'Fermé',
  ANNULE: 'Annulé',
};

export const LIBELLES_RISQUE: Record<ClasseRisque, string> = {
  FAIBLE: 'Faible',
  MOYEN: 'Moyen',
  ELEVE: 'Élevé',
};

/** Définitions des indicateurs (cahier des charges 5.6), affichées à côté de chaque valeur. */
export const DEFINITIONS = {
  volume: 'Nombre de tickets dans les filtres choisis, tickets annulés exclus.',
  backlog: 'Tickets non résolus : statuts nouveau, en cours et en attente.',
  delaiMedian:
    "Médiane de (date de résolution − date d'ouverture), tickets résolus seulement, durées de plus de 90 jours exclues.",
  delaiMoyen:
    "Moyenne de (date de résolution − date d'ouverture), tickets résolus seulement, durées de plus de 90 jours exclues.",
  respect:
    'Tickets résolus dans le délai / tickets résolus dont le respect du SLA est connu × 100.',
  depassement: '100 − taux de respect du SLA, sur la même population.',
  dansDelai: 'Tickets résolus dont le SLA a été respecté (résultat réel).',
  horsDelai: 'Tickets résolus dont le SLA a été dépassé (résultat réel).',
  aRisque:
    "Tickets ouverts dont la dernière prédiction est « élevé ». C'est une prédiction du modèle, pas un résultat réel.",
} as const;

const NOMBRE = new Intl.NumberFormat('fr-FR');
const DECIMAL = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 1 });

export const nombre = (valeur: number | null | undefined) =>
  valeur == null ? '—' : NOMBRE.format(valeur);
export const decimal = (valeur: number | null | undefined) =>
  valeur == null ? '—' : DECIMAL.format(valeur);
