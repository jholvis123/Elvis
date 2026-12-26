"""
Repositorio abstracto para AuthSession.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Optional
from uuid import UUID

from ..entities.auth_session import AuthSession


class AuthSessionRepository(ABC):
    """Interfaz del repositorio de sesiones."""

    @abstractmethod
    def add(self, session: AuthSession) -> AuthSession:
        """Guarda una sesión nueva."""

    @abstractmethod
    def get(self, session_id: UUID) -> Optional[AuthSession]:
        """Obtiene una sesión por su ID."""

    @abstractmethod
    def rotate(
        self, session_id: UUID, old_jti: str, new_jti: str, expires_at: datetime
    ) -> bool:
        """Cambia el refresh vigente solo si sigue siendo `old_jti`."""

    @abstractmethod
    def revoke(self, session_id: UUID) -> None:
        """Anula la sesión."""

    @abstractmethod
    def delete_expired(self) -> None:
        """Borra las sesiones caducadas."""
