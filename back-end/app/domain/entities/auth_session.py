"""
Entidad AuthSession - una sesión iniciada, que se puede anular en el servidor.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4


@dataclass
class AuthSession:
    """Sesión de un usuario. `refresh_jti` es el único refresh token vigente."""

    user_id: UUID
    expires_at: datetime
    id: UUID = field(default_factory=uuid4)
    refresh_jti: str = field(default_factory=lambda: str(uuid4()))
    previous_jti: Optional[str] = None
    rotated_at: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    revoked_at: Optional[datetime] = None

    def is_active(self, now: Optional[datetime] = None) -> bool:
        return self.revoked_at is None and self.expires_at > (now or datetime.utcnow())
