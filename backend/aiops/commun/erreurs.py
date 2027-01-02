"""Erreur métier : un refus prévu par les règles, rendu par l'API au format commun
{ status, code, message, horodatage, details? } (docs/contrats/openapi.yaml)."""

from typing import Any


class ErreurMetier(Exception):
    def __init__(self, status: int, code: str, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.details = details
