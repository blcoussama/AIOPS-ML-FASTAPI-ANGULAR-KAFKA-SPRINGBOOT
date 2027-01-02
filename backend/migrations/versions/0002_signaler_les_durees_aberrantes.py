"""Signaler les durées de résolution aberrantes : colonne `tickets.duree_aberrante` (règle 5.1-7).

Révision : 0002
Précédente : 0001
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Plus de 90 jours, comme aiops.donnees.nettoyer.SEUIL_DUREE_ABERRANTE_MINUTES (valeur figée dans la migration)
SEUIL_MINUTES = 90 * 24 * 60


def upgrade() -> None:
    op.add_column(
        "tickets", sa.Column("duree_aberrante", sa.Boolean(), server_default=sa.text("false"), nullable=False)
    )
    # Tickets déjà importés : même règle qu'à l'import
    op.execute(f"UPDATE tickets SET duree_aberrante = true WHERE duree_resolution_minutes > {SEUIL_MINUTES}")


def downgrade() -> None:
    op.drop_column("tickets", "duree_aberrante")
