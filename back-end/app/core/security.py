"""
Utilidades de seguridad: hashing de contraseñas.
"""

from functools import lru_cache
from typing import Optional

import bcrypt


def _password_bytes(password: str) -> bytes:
    """bcrypt limita a 72 bytes; truncar en límite UTF-8 seguro."""
    raw = password.encode("utf-8")
    if len(raw) <= 72:
        return raw
    return raw[:72]


def get_password_hash(password: str) -> str:
    """Genera un hash seguro de la contraseña."""
    # bcrypt directo: evita ValueError de passlib 1.7.4 detect_wrap_bug
    # con bcrypt>=4.1 incluso para passwords cortas.
    return bcrypt.hashpw(_password_bytes(password), bcrypt.gensalt()).decode("ascii")


@lru_cache(maxsize=1)
def _dummy_hash() -> str:
    return get_password_hash("contraseña-que-no-es-de-nadie")


def verify_login(plain_password: str, hashed_password: Optional[str]) -> bool:
    """
    Comprueba la contraseña de un login. Si el usuario no existe hace el mismo
    trabajo, para que el tiempo de respuesta no revele qué correos existen.
    """
    matches = verify_password(plain_password, hashed_password or _dummy_hash())
    return matches and hashed_password is not None


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifica que la contraseña coincida con el hash."""
    try:
        return bcrypt.checkpw(
            _password_bytes(plain_password),
            hashed_password.encode("ascii"),
        )
    except (ValueError, TypeError):
        return False
