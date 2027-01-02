"""Créer les comptes de démonstration (un par rôle), mots de passe lus dans l'environnement

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa
from alembic import op

from aiops.commun.comptes import COMPTES_DEMO, comptes_a_creer

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for compte in comptes_a_creer():
        op.get_bind().execute(
            sa.text(
                "INSERT INTO utilisateurs (identifiant, mot_de_passe, role) "
                "VALUES (:identifiant, :mot_de_passe, CAST(:role AS role)) "
                "ON CONFLICT (identifiant) DO UPDATE SET mot_de_passe = EXCLUDED.mot_de_passe, role = EXCLUDED.role"
            ),
            compte,
        )


def downgrade() -> None:
    identifiants = list(COMPTES_DEMO)
    connexion = op.get_bind()
    comptes = "SELECT id FROM utilisateurs WHERE identifiant = ANY(:identifiants)"
    for table, colonne in (("imports", "importe_par"), ("predictions", "demandee_par"), ("parametres", "modifie_par")):
        connexion.execute(
            sa.text(f"UPDATE {table} SET {colonne} = NULL WHERE {colonne} IN ({comptes})"),
            {"identifiants": identifiants},
        )
    connexion.execute(
        sa.text("DELETE FROM utilisateurs WHERE identifiant = ANY(:identifiants)"), {"identifiants": identifiants}
    )
