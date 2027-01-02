"""Configuration lue dans les variables d'environnement (jamais de secret dans le code)."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Configuration(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    # Adresse complète de la base ; si elle est absente, elle est construite à partir des variables POSTGRES_*.
    aiops_database_url: str | None = None
    postgres_user: str = "aiops"
    postgres_password: str = ""
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "aiops"
    # Dossier des modèles sauvegardés (artefacts/<version>/modele.joblib), hors Git
    aiops_dossier_artefacts: Path = Path(__file__).resolve().parents[2] / "artefacts"
    # Adresses autorisées à appeler l'API depuis un navigateur (CORS), séparées par des virgules
    aiops_origines: str = "http://localhost:4200"
    # Clé de signature des jetons JWT (obligatoire pour se connecter) et durée de validité d'un jeton
    aiops_cle_jeton: str | None = None
    aiops_duree_jeton_heures: int = 8

    @property
    def url_base(self) -> str:
        if self.aiops_database_url:
            return self.aiops_database_url
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache
def configuration() -> Configuration:
    return Configuration()
