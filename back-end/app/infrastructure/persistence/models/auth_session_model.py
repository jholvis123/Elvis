"""
Modelo SQLAlchemy para AuthSession.
"""

from datetime import datetime

from sqlalchemy import CHAR, Column, DateTime, ForeignKey

from ..base import Base


class AuthSessionModel(Base):
    """Sesiones iniciadas. Solo guarda identificadores, nunca los tokens."""

    __tablename__ = "auth_sessions"

    id = Column(CHAR(36), primary_key=True)
    user_id = Column(
        CHAR(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    refresh_jti = Column(CHAR(36), nullable=False)
    previous_jti = Column(CHAR(36))
    rotated_at = Column(DateTime)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=False, index=True)
    revoked_at = Column(DateTime)
