// Rôles de l'application (cahier des charges 3.3), tels que l'API les rend dans le jeton.
export const ROLES = ['AGENT', 'RESPONSABLE', 'DATA_SCIENTIST', 'ADMIN'] as const;
export type Role = (typeof ROLES)[number];

export const LIBELLES_ROLES: Record<Role, string> = {
  AGENT: 'Agent support',
  RESPONSABLE: 'Responsable support',
  DATA_SCIENTIST: 'Data scientist',
  ADMIN: 'Administrateur',
};
