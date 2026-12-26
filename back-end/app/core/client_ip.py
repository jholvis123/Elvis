"""
IP real del visitante.

Detrás de un proxy, `request.client.host` es la IP del proxy. Solo se lee la
cabecera configurada en CLIENT_IP_HEADER, que debe ser una que el proxy
sobrescriba siempre (CF-Connecting-IP en Render, X-Real-IP en nginx).
X-Forwarded-For no sirve: el visitante puede mandar la suya.
"""

import ipaddress
from typing import Optional

from starlette.requests import HTTPConnection

from .config import settings


def get_client_ip(request: HTTPConnection) -> Optional[str]:
    """IP del visitante, o None si no se conoce."""
    if settings.CLIENT_IP_HEADER:
        raw = (request.headers.get(settings.CLIENT_IP_HEADER) or "").strip()
        try:
            return str(ipaddress.ip_address(raw))
        except ValueError:
            pass
    return request.client.host if request.client else None


def get_rate_limit_key(request: HTTPConnection) -> str:
    """Clave de límite: solo la IP. En IPv6 cuenta la red /64 completa,
    porque un mismo cliente puede usar cualquier dirección de su /64."""
    ip = get_client_ip(request)
    if not ip:
        return "desconocido"
    try:
        parsed = ipaddress.ip_address(ip)
    except ValueError:
        return ip
    if parsed.version == 6:
        return str(ipaddress.ip_network(f"{parsed}/64", strict=False))
    return ip
