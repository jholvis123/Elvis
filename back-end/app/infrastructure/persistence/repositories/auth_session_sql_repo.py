"""
Implementación SQL del repositorio de sesiones.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from ....domain.entities.auth_session import AuthSession
from ....domain.repositories.auth_session_repo import AuthSessionRepository
from ..models.auth_session_model import AuthSessionModel


class AuthSessionSqlRepository(AuthSessionRepository):
    """Repositorio SQL de sesiones."""

    def __init__(self, db: Session):
        self.db = db

    def add(self, session: AuthSession) -> AuthSession:
        self.db.add(
            AuthSessionModel(
                id=str(session.id),
                user_id=str(session.user_id),
                refresh_jti=session.refresh_jti,
                created_at=session.created_at,
                expires_at=session.expires_at,
            )
        )
        self.db.commit()
        return session

    def get(self, session_id: UUID) -> Optional[AuthSession]:
        row = (
            self.db.query(AuthSessionModel)
            .filter(AuthSessionModel.id == str(session_id))
            .populate_existing()
            .first()
        )
        if row is None:
            return None
        return AuthSession(
            id=UUID(row.id),
            user_id=UUID(row.user_id),
            refresh_jti=row.refresh_jti,
            previous_jti=row.previous_jti,
            rotated_at=row.rotated_at,
            created_at=row.created_at,
            expires_at=row.expires_at,
            revoked_at=row.revoked_at,
        )

    def rotate(
        self, session_id: UUID, old_jti: str, new_jti: str, expires_at: datetime
    ) -> bool:
        # La condición va en el UPDATE: dos peticiones a la vez no rotan ambas.
        changed = (
            self.db.query(AuthSessionModel)
            .filter(
                AuthSessionModel.id == str(session_id),
                AuthSessionModel.refresh_jti == old_jti,
                AuthSessionModel.revoked_at.is_(None),
            )
            .update(
                {
                    "refresh_jti": new_jti,
                    "previous_jti": old_jti,
                    "rotated_at": datetime.utcnow(),
                    "expires_at": expires_at,
                },
                synchronize_session=False,
            )
        )
        self.db.commit()
        return changed == 1

    def revoke(self, session_id: UUID) -> None:
        self.db.query(AuthSessionModel).filter(
            AuthSessionModel.id == str(session_id),
            AuthSessionModel.revoked_at.is_(None),
        ).update({"revoked_at": datetime.utcnow()}, synchronize_session=False)
        self.db.commit()

    def delete_expired(self) -> None:
        self.db.query(AuthSessionModel).filter(
            AuthSessionModel.expires_at < datetime.utcnow()
        ).delete(synchronize_session=False)
        self.db.commit()
