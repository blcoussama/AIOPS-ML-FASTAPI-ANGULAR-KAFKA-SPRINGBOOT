"""Créer le schéma initial de la base aiops : les 7 tables du contrat (docs/contrats/base-de-donnees.md).

Révision : 0001
Précédente : aucune
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "modeles",
        sa.Column("version", sa.Text(), nullable=False),
        sa.Column(
            "algorithme",
            sa.Enum("BASELINE", "REGRESSION_LOGISTIQUE", "RANDOM_FOREST", name="algorithme"),
            nullable=False,
        ),
        sa.Column("entraine_le", sa.DateTime(timezone=True), nullable=False),
        sa.Column("version_jeu", sa.Text(), nullable=False),
        sa.Column("variables", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("parametres", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("metriques", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("chemin_artefact", sa.Text(), nullable=False),
        sa.Column("en_service", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.PrimaryKeyConstraint("version", name=op.f("pk_modeles")),
    )
    op.create_index(
        "uq_modeles_un_seul_en_service", "modeles", ["en_service"], unique=True, postgresql_where=sa.text("en_service")
    )
    op.create_table(
        "utilisateurs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("identifiant", sa.Text(), nullable=False),
        sa.Column("mot_de_passe", sa.Text(), nullable=False),
        sa.Column("role", sa.Enum("AGENT", "RESPONSABLE", "DATA_SCIENTIST", "ADMIN", name="role"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_utilisateurs")),
        sa.UniqueConstraint("identifiant", name=op.f("uq_utilisateurs_identifiant")),
    )
    op.create_table(
        "imports",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("fichier", sa.Text(), nullable=False),
        sa.Column("importe_le", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("importe_par", sa.Integer(), nullable=True),
        sa.Column("lignes_lues", sa.Integer(), nullable=False),
        sa.Column("lignes_acceptees", sa.Integer(), nullable=False),
        sa.Column("lignes_rejetees", sa.Integer(), nullable=False),
        sa.Column("doublons", sa.Integer(), nullable=False),
        sa.Column("version_jeu", sa.Text(), nullable=True),
        sa.CheckConstraint(
            "lignes_lues >= 0 AND lignes_acceptees >= 0 AND lignes_rejetees >= 0 AND doublons >= 0",
            name=op.f("ck_imports_compteurs_positifs"),
        ),
        sa.ForeignKeyConstraint(["importe_par"], ["utilisateurs.id"], name=op.f("fk_imports_importe_par_utilisateurs")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_imports")),
    )
    op.create_table(
        "parametres",
        sa.Column("cle", sa.Text(), nullable=False),
        sa.Column("valeur", sa.Text(), nullable=False),
        sa.Column("modifie_par", sa.Integer(), nullable=True),
        sa.Column("modifie_le", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["modifie_par"], ["utilisateurs.id"], name=op.f("fk_parametres_modifie_par_utilisateurs")
        ),
        sa.PrimaryKeyConstraint("cle", name=op.f("pk_parametres")),
    )
    op.create_table(
        "predictions",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("numero_ticket", sa.Text(), nullable=True),
        sa.Column("calculee_le", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("entrees", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("probabilite", sa.Numeric(precision=5, scale=4), nullable=False),
        sa.Column("classe_risque", sa.Enum("FAIBLE", "MOYEN", "ELEVE", name="classe_risque"), nullable=False),
        sa.Column("version_modele", sa.Text(), nullable=False),
        sa.Column("origine", sa.Enum("DEMANDE", "TEMPS_REEL", name="origine_prediction"), nullable=False),
        sa.Column("evenement_id", sa.Text(), nullable=True),
        sa.Column("demandee_par", sa.Integer(), nullable=True),
        sa.CheckConstraint("probabilite BETWEEN 0 AND 1", name=op.f("ck_predictions_probabilite_entre_0_et_1")),
        sa.ForeignKeyConstraint(
            ["demandee_par"], ["utilisateurs.id"], name=op.f("fk_predictions_demandee_par_utilisateurs")
        ),
        sa.ForeignKeyConstraint(
            ["version_modele"], ["modeles.version"], name=op.f("fk_predictions_version_modele_modeles")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_predictions")),
        sa.UniqueConstraint("evenement_id", name=op.f("uq_predictions_evenement_id")),
    )
    op.create_index(op.f("ix_predictions_calculee_le"), "predictions", ["calculee_le"], unique=False)
    op.create_index(
        op.f("ix_predictions_numero_ticket_calculee_le"), "predictions", ["numero_ticket", "calculee_le"], unique=False
    )
    op.create_table(
        "tickets",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("numero", sa.Text(), nullable=False),
        sa.Column("ouvert_le", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolu_le", sa.DateTime(timezone=True), nullable=True),
        sa.Column("priorite", sa.Enum("CRITIQUE", "HAUTE", "MOYENNE", "BASSE", name="priorite"), nullable=False),
        sa.Column(
            "statut",
            sa.Enum("NOUVEAU", "EN_COURS", "EN_ATTENTE", "RESOLU", "FERME", "ANNULE", name="statut"),
            nullable=False,
        ),
        sa.Column("categorie", sa.Text(), nullable=False),
        sa.Column("sous_categorie", sa.Text(), nullable=True),
        sa.Column("groupe", sa.Text(), nullable=True),
        sa.Column("canal", sa.Text(), nullable=True),
        sa.Column("valeurs_origine", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("delai_promis_minutes", sa.Integer(), nullable=True),
        sa.Column("duree_resolution_minutes", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("sla_depasse", sa.Boolean(), nullable=True),
        sa.Column("import_id", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "delai_promis_minutes IS NULL OR delai_promis_minutes >= 0", name=op.f("ck_tickets_delai_promis_positif")
        ),
        sa.CheckConstraint(
            "duree_resolution_minutes IS NULL OR duree_resolution_minutes >= 0",
            name=op.f("ck_tickets_duree_resolution_positive"),
        ),
        sa.CheckConstraint(
            "resolu_le IS NULL OR resolu_le >= ouvert_le", name=op.f("ck_tickets_resolution_apres_ouverture")
        ),
        sa.ForeignKeyConstraint(["import_id"], ["imports.id"], name=op.f("fk_tickets_import_id_imports")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tickets")),
        sa.UniqueConstraint("numero", name=op.f("uq_tickets_numero")),
    )
    op.create_index(op.f("ix_tickets_categorie"), "tickets", ["categorie"], unique=False)
    op.create_index(op.f("ix_tickets_ouvert_le"), "tickets", ["ouvert_le"], unique=False)
    op.create_index(op.f("ix_tickets_priorite_statut"), "tickets", ["priorite", "statut"], unique=False)
    op.create_table(
        "tickets_bruts",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("import_id", sa.Integer(), nullable=False),
        sa.Column("numero_ligne", sa.Integer(), nullable=False),
        sa.Column("contenu", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("motif_rejet", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["import_id"], ["imports.id"], name=op.f("fk_tickets_bruts_import_id_imports")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tickets_bruts")),
        sa.UniqueConstraint("import_id", "numero_ligne", name=op.f("uq_tickets_bruts_import_id_numero_ligne")),
    )
    # Valeur par défaut du cahier des charges (5.8) ; les seuils de risque sont fixés après l'évaluation du modèle
    parametres = sa.table("parametres", sa.column("cle", sa.Text()), sa.column("valeur", sa.Text()))
    op.bulk_insert(parametres, [{"cle": "rythme_simulateur_secondes", "valeur": "2"}])


def downgrade() -> None:
    op.drop_table("tickets_bruts")
    op.drop_index(op.f("ix_tickets_priorite_statut"), table_name="tickets")
    op.drop_index(op.f("ix_tickets_ouvert_le"), table_name="tickets")
    op.drop_index(op.f("ix_tickets_categorie"), table_name="tickets")
    op.drop_table("tickets")
    op.drop_index(op.f("ix_predictions_numero_ticket_calculee_le"), table_name="predictions")
    op.drop_index(op.f("ix_predictions_calculee_le"), table_name="predictions")
    op.drop_table("predictions")
    op.drop_table("parametres")
    op.drop_table("imports")
    op.drop_table("utilisateurs")
    op.drop_index("uq_modeles_un_seul_en_service", table_name="modeles", postgresql_where=sa.text("en_service"))
    op.drop_table("modeles")
    for nom in ("algorithme", "role", "classe_risque", "origine_prediction", "priorite", "statut"):
        sa.Enum(name=nom).drop(op.get_bind(), checkfirst=True)
