"""Tables SQLAlchemy. Le schéma réel est créé par les migrations Alembic (migrations/versions/) ;
un test vérifie que ces classes et la dernière migration décrivent exactement le même schéma."""

from datetime import datetime
from decimal import Decimal
from enum import Enum as EnumPython
from typing import Any

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    Numeric,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from aiops.bdd.enumerations import Algorithme, ClasseRisque, OriginePrediction, Priorite, Role, Statut

# Noms de contraintes stables, pour que les migrations restent lisibles et reproductibles
CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


def enumeration(classe: type[EnumPython], nom: str) -> Enum:
    """Type PostgreSQL qui range le nom de chaque valeur (CRITIQUE, HAUTE…)."""
    return Enum(classe, name=nom, values_callable=lambda valeurs: [v.value for v in valeurs])


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=CONVENTION)


class Utilisateur(Base):
    __tablename__ = "utilisateurs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    identifiant: Mapped[str] = mapped_column(Text, unique=True)
    # Empreinte bcrypt, jamais le mot de passe lui-même
    mot_de_passe: Mapped[str] = mapped_column(Text)
    role: Mapped[Role] = mapped_column(enumeration(Role, "role"))


class Import(Base):
    __tablename__ = "imports"
    __table_args__ = (
        CheckConstraint(
            "lignes_lues >= 0 AND lignes_acceptees >= 0 AND lignes_rejetees >= 0 AND doublons >= 0",
            name="compteurs_positifs",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    fichier: Mapped[str] = mapped_column(Text)
    importe_le: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    importe_par: Mapped[int | None] = mapped_column(ForeignKey("utilisateurs.id"))
    lignes_lues: Mapped[int] = mapped_column(Integer)
    lignes_acceptees: Mapped[int] = mapped_column(Integer)
    lignes_rejetees: Mapped[int] = mapped_column(Integer)
    doublons: Mapped[int] = mapped_column(Integer)
    version_jeu: Mapped[str | None] = mapped_column(Text)


class TicketBrut(Base):
    """Chaque ligne lue, telle quelle, pour pouvoir refaire le nettoyage (règle 5.1-8)."""

    __tablename__ = "tickets_bruts"
    __table_args__ = (UniqueConstraint("import_id", "numero_ligne"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    import_id: Mapped[int] = mapped_column(ForeignKey("imports.id"))
    numero_ligne: Mapped[int] = mapped_column(Integer)
    contenu: Mapped[dict[str, Any]] = mapped_column(JSONB)
    motif_rejet: Mapped[str | None] = mapped_column(Text)


class Ticket(Base):
    """Les tickets nettoyés, utilisés par le modèle et les indicateurs."""

    __tablename__ = "tickets"
    __table_args__ = (
        CheckConstraint("resolu_le IS NULL OR resolu_le >= ouvert_le", name="resolution_apres_ouverture"),
        CheckConstraint("delai_promis_minutes IS NULL OR delai_promis_minutes >= 0", name="delai_promis_positif"),
        CheckConstraint(
            "duree_resolution_minutes IS NULL OR duree_resolution_minutes >= 0", name="duree_resolution_positive"
        ),
        Index(None, "ouvert_le"),
        Index(None, "priorite", "statut"),
        Index(None, "categorie"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    numero: Mapped[str] = mapped_column(Text, unique=True)
    ouvert_le: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    resolu_le: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    priorite: Mapped[Priorite] = mapped_column(enumeration(Priorite, "priorite"))
    statut: Mapped[Statut] = mapped_column(enumeration(Statut, "statut"))
    categorie: Mapped[str] = mapped_column(Text)
    sous_categorie: Mapped[str | None] = mapped_column(Text)
    groupe: Mapped[str | None] = mapped_column(Text)
    canal: Mapped[str | None] = mapped_column(Text)
    valeurs_origine: Mapped[dict[str, Any]] = mapped_column(JSONB)
    delai_promis_minutes: Mapped[int | None] = mapped_column(Integer)
    # Jamais une variable du modèle (règle 5.3-2)
    duree_resolution_minutes: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    # Plus de 90 jours (règle 5.1-7) : signalée, exclue des indicateurs de délai
    duree_aberrante: Mapped[bool] = mapped_column(server_default=text("false"))
    sla_depasse: Mapped[bool | None]
    import_id: Mapped[int] = mapped_column(ForeignKey("imports.id"))


class Modele(Base):
    __tablename__ = "modeles"
    __table_args__ = (
        # Un seul modèle en service à la fois
        Index("uq_modeles_un_seul_en_service", "en_service", unique=True, postgresql_where=text("en_service")),
    )

    version: Mapped[str] = mapped_column(Text, primary_key=True)
    algorithme: Mapped[Algorithme] = mapped_column(enumeration(Algorithme, "algorithme"))
    entraine_le: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    version_jeu: Mapped[str] = mapped_column(Text)
    variables: Mapped[list[str]] = mapped_column(JSONB)
    parametres: Mapped[dict[str, Any]] = mapped_column(JSONB)
    metriques: Mapped[dict[str, Any]] = mapped_column(JSONB)
    chemin_artefact: Mapped[str] = mapped_column(Text)
    en_service: Mapped[bool] = mapped_column(server_default=text("false"))


class Prediction(Base):
    __tablename__ = "predictions"
    __table_args__ = (
        CheckConstraint("probabilite BETWEEN 0 AND 1", name="probabilite_entre_0_et_1"),
        Index(None, "calculee_le"),
        Index(None, "numero_ticket", "calculee_le"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    numero_ticket: Mapped[str | None] = mapped_column(Text)
    calculee_le: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    entrees: Mapped[dict[str, Any]] = mapped_column(JSONB)
    probabilite: Mapped[Decimal] = mapped_column(Numeric(5, 4))
    classe_risque: Mapped[ClasseRisque] = mapped_column(enumeration(ClasseRisque, "classe_risque"))
    version_modele: Mapped[str] = mapped_column(ForeignKey("modeles.version"))
    origine: Mapped[OriginePrediction] = mapped_column(enumeration(OriginePrediction, "origine_prediction"))
    # Un ticket reçu deux fois n'est noté qu'une fois (règle 5.7-3) ; vide pour une demande
    evenement_id: Mapped[str | None] = mapped_column(Text, unique=True)
    demandee_par: Mapped[int | None] = mapped_column(ForeignKey("utilisateurs.id"))


class Parametre(Base):
    __tablename__ = "parametres"

    cle: Mapped[str] = mapped_column(Text, primary_key=True)
    valeur: Mapped[str] = mapped_column(Text)
    modifie_par: Mapped[int | None] = mapped_column(ForeignKey("utilisateurs.id"))
    modifie_le: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
