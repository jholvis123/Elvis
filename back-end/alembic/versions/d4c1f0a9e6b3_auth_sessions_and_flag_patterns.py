"""Sesiones anulables y flags con patrón.

Revision ID: d4c1f0a9e6b3
Revises: c8a41e0b7d22
Create Date: 2026-12-26 10:30:00.000000

- auth_sessions: permite cerrar una sesión en el servidor.
- ctfs.flag_hash pasa a 500 caracteres: un patrón no cabe en 64.
- Los patrones ya guardados quedaron marcados como hash por un error; un hash
  SHA-256 siempre mide 64, así que lo que mida otra cosa es un patrón.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "d4c1f0a9e6b3"
down_revision: Union[str, None] = "c8a41e0b7d22"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Con DEBUG=true la app crea las tablas al arrancar, así que puede existir ya.
    if "auth_sessions" not in sa.inspect(op.get_bind()).get_table_names():
        op.create_table(
            "auth_sessions",
            sa.Column("id", sa.CHAR(length=36), nullable=False),
            sa.Column("user_id", sa.CHAR(length=36), nullable=False),
            sa.Column("refresh_jti", sa.CHAR(length=36), nullable=False),
            sa.Column("previous_jti", sa.CHAR(length=36), nullable=True),
            sa.Column("rotated_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("expires_at", sa.DateTime(), nullable=False),
            sa.Column("revoked_at", sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_auth_sessions_user_id", "auth_sessions", ["user_id"])
        op.create_index("ix_auth_sessions_expires_at", "auth_sessions", ["expires_at"])

    with op.batch_alter_table("ctfs") as batch:
        batch.alter_column(
            "flag_hash",
            existing_type=sa.String(length=64),
            type_=sa.String(length=500),
            existing_nullable=True,
        )

    ctfs = sa.table(
        "ctfs", sa.column("flag_hash", sa.String), sa.column("is_flag_regex", sa.Boolean)
    )
    op.execute(
        ctfs.update()
        .where(ctfs.c.flag_hash.isnot(None))
        .where(sa.func.length(ctfs.c.flag_hash) != 64)
        .values(is_flag_regex=True)
    )


def downgrade() -> None:
    # flag_hash se queda en 500: acortarla cortaría los patrones guardados.
    op.drop_table("auth_sessions")
