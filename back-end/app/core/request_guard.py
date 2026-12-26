"""
Filtro de entrada (ASGI): límite general por IP y tamaño máximo del cuerpo.

Actúa antes de leer el cuerpo, así que una petición enorme o repetida no llega
a ocupar memoria.
"""

from typing import Optional

from fastapi import HTTPException
from limits import parse
from starlette.requests import Request
from starlette.responses import JSONResponse

from .client_ip import get_rate_limit_key
from .config import settings
from .security_middleware import limiter

_MB = 1024 * 1024
GENERAL_LIMIT = parse("300/minute")
TOO_LARGE_DETAIL = "La petición supera el tamaño permitido."
TOO_MANY_DETAIL = "Demasiadas solicitudes. Por favor, intenta más tarde."

# Rutas de subida (solo admin). El margen cubre las cabeceras multipart.
_IMAGE_UPLOAD_PATHS = ("/writeups/upload-image", "/portfolio/avatar")
_FILE_UPLOAD_PATH = "/attachments/upload"


def _has_valid_token(request: Request) -> bool:
    from ..infrastructure.security.jwt_provider import JWTProvider

    scheme, _, token = (request.headers.get("Authorization") or "").partition(" ")
    if scheme.lower() != "bearer":
        token = request.cookies.get("access_token") or ""
    token = token.strip()
    return bool(token) and JWTProvider().verify_access_token(token) is not None


def _max_body(request: Request) -> int:
    path = request.url.path.rstrip("/")
    if path.endswith(_FILE_UPLOAD_PATH):
        limit = settings.MAX_FILE_SIZE + _MB
    elif path.endswith(_IMAGE_UPLOAD_PATHS):
        limit = 11 * _MB
    else:
        return settings.MAX_BODY_SIZE
    # Sin sesión no se acepta un archivo grande, ni siquiera para rechazarlo después.
    return limit if _has_valid_token(request) else settings.MAX_BODY_SIZE


def _content_length(request: Request) -> Optional[int]:
    try:
        return int(request.headers.get("content-length", ""))
    except ValueError:
        return None


class RequestGuardMiddleware:
    """Rechaza con 429 (demasiadas peticiones) o 413 (cuerpo demasiado grande)."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request = Request(scope)
        if request.method != "OPTIONS" and not request.url.path.endswith("/health"):
            if not limiter.limiter.hit(
                GENERAL_LIMIT, "general", get_rate_limit_key(request)
            ):
                response = JSONResponse(
                    {"detail": TOO_MANY_DETAIL, "retry_after": "60"},
                    status_code=429,
                    headers={"Retry-After": "60"},
                )
                await response(scope, receive, send)
                return

        limit = _max_body(request)
        declared = _content_length(request)
        if declared is not None and declared > limit:
            response = JSONResponse({"detail": TOO_LARGE_DETAIL}, status_code=413)
            await response(scope, receive, send)
            return

        received = 0

        async def limited_receive():
            # Cubre los cuerpos sin Content-Length (chunked).
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > limit:
                    raise HTTPException(status_code=413, detail=TOO_LARGE_DETAIL)
            return message

        await self.app(scope, limited_receive, send)
