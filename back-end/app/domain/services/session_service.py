"""
Servicio de dominio para sesiones: abrir, renovar y cerrar.
"""

from datetime import datetime, timedelta
from typing import Optional
from uuid import UUID, uuid4

from ..entities.auth_session import AuthSession
from ..repositories.auth_session_repo import AuthSessionRepository

# Dos pestañas pueden renovar a la vez con el mismo token: no es un robo.
REUSE_GRACE = timedelta(seconds=20)
# Aunque se renueve cada día, la sesión no dura más que esto.
MAX_SESSION_AGE = timedelta(days=30)


class SessionService:
    """Reglas de las sesiones guardadas en el servidor."""

    def __init__(self, repository: AuthSessionRepository, refresh_days: int):
        self.repository = repository
        self.refresh_ttl = timedelta(days=refresh_days)

    def open(self, user_id: UUID) -> AuthSession:
        self.repository.delete_expired()
        return self.repository.add(
            AuthSession(user_id=user_id, expires_at=datetime.utcnow() + self.refresh_ttl)
        )

    def get_active(self, session_id: Optional[str], user_id: str) -> Optional[AuthSession]:
        """La sesión si existe, es de ese usuario y sigue abierta."""
        try:
            session = self.repository.get(UUID(session_id or ""))
        except ValueError:
            return None
        if session is None or str(session.user_id) != user_id or not session.is_active():
            return None
        return session

    def renew(
        self, session_id: Optional[str], user_id: str, jti: Optional[str]
    ) -> Optional[AuthSession]:
        """
        Cambia el refresh token. Si llega uno ya usado, alguien más lo tiene:
        se anula la sesión entera.
        """
        session = self.get_active(session_id, user_id)
        if session is None or not jti:
            return None

        now = datetime.utcnow()
        expires_at = min(now + self.refresh_ttl, session.created_at + MAX_SESSION_AGE)
        self.repository.rotate(session.id, jti, str(uuid4()), expires_at)

        session = self.get_active(session_id, user_id)
        if session is None:
            return None
        recently_rotated = (
            session.rotated_at is not None and now - session.rotated_at <= REUSE_GRACE
        )
        if session.previous_jti == jti and recently_rotated:
            return session

        self.repository.revoke(session.id)
        return None

    def close(self, session_id: Optional[str]) -> None:
        try:
            self.repository.revoke(UUID(session_id or ""))
        except ValueError:
            return
