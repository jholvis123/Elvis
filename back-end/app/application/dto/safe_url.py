"""
Tipos de URL para los DTO de entrada.

Impiden guardar enlaces que ejecuten código (`javascript:`, `data:`...).
"""

import re
from typing import Annotated, Optional
from urllib.parse import urlsplit

from pydantic import AfterValidator

_DANGEROUS_SCHEMES = ("javascript:", "data:", "vbscript:", "file:", "blob:")
# El navegador ignora espacios y caracteres de control dentro del esquema.
_IGNORED_BY_BROWSER = re.compile(r"[\x00-\x20\x7f]")


def _reject_dangerous(value: Optional[str]) -> Optional[str]:
    if value and _IGNORED_BY_BROWSER.sub("", value).lower().startswith(
        _DANGEROUS_SCHEMES
    ):
        raise ValueError("El enlace no está permitido")
    return value


def _require_http(value: Optional[str]) -> Optional[str]:
    if not value:
        return value
    try:
        parts = urlsplit(value)
    except ValueError:
        parts = None
    if parts is None or parts.scheme.lower() not in ("http", "https") or not parts.netloc:
        raise ValueError("El enlace debe empezar con http:// o https://")
    return value


# Enlace externo: solo http(s).
HttpLink = Annotated[Optional[str], AfterValidator(_require_http)]
# Ruta propia, imagen o dato de contacto: cualquier cosa menos lo ejecutable.
SafeLink = Annotated[str, AfterValidator(_reject_dangerous)]
