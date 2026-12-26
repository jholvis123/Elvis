"""
Middleware de seguridad para agregar headers y rate limiting.
"""

import hmac
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded

from .client_ip import get_rate_limit_key
from .config import settings


# Límites por ruta. El límite general por IP está en request_guard.py.
limiter = Limiter(
    key_func=get_rate_limit_key, 
    storage_uri="memory://",  # En producción usar Redis
    strategy="fixed-window",
)

# Rate limits específicos por tipo de endpoint
RATE_LIMITS = {
    "login": "10/minute;50/hour",
    "refresh": "30/minute",
    "register": "5/hour",
    "flag_submit": "20/minute",  # Envío de flags (~20/minuto por IP)
    "contact": "5/hour",        # Formulario de contacto por IP
}

# Métodos que no mutan estado no requieren CSRF
_CSRF_SAFE_METHODS = {"GET", "HEAD", "OPTIONS", "TRACE"}
# Login/registro aún no tienen cookie CSRF; logout/refresh se tratan igual
_CSRF_EXEMPT_SUFFIXES = (
    "/auth/login",
    "/auth/register",
    "/auth/logout",
    "/auth/refresh",
)
# Header exacto que envía authInterceptor de Angular (X-CSRF-Token)
CSRF_HEADER_NAME = "X-CSRF-Token"
CSRF_COOKIE_NAME = "csrf_token"



def _bearer_access_token_verified(authorization: str) -> bool:
    """True only when Authorization carries a non-empty Bearer access JWT that verifies.

    Empty `Bearer ` / invalid JWT → False (must not skip CSRF; must not imply cookie auth).
    """
    if not authorization:
        return False
    scheme, _, remainder = authorization.partition(" ")
    if scheme.lower() != "bearer":
        return False
    raw = remainder.strip()
    if not raw:
        return False
    from ..infrastructure.security.jwt_provider import JWTProvider

    return JWTProvider().verify_access_token(raw) is not None


async def csrf_protect_middleware(request: Request, call_next):
    """
    Double-submit CSRF usando el header X-CSRF-Token que envía Angular.

    Solo se exige en flujo cookie (double-submit).
    Requests con Authorization: Bearer ... no requieren CSRF
    (el token no es enviado automáticamente por el navegador cross-site).
    """
    if request.method.upper() in _CSRF_SAFE_METHODS:
        return await call_next(request)

    path = request.url.path
    if any(path.endswith(suffix) for suffix in _CSRF_EXEMPT_SUFFIXES):
        return await call_next(request)

    auth = request.headers.get("Authorization") or ""
    if _bearer_access_token_verified(auth):
        return await call_next(request)

    cookie_token = request.cookies.get(CSRF_COOKIE_NAME)
    if not cookie_token:
        return await call_next(request)

    header_token = request.headers.get(CSRF_HEADER_NAME)
    if not header_token or not hmac.compare_digest(
        cookie_token.encode("utf-8"), header_token.encode("utf-8")
    ):
        return JSONResponse(
            status_code=403,
            content={"detail": "CSRF token mismatch"},
        )

    return await call_next(request)


async def security_headers_middleware(request: Request, call_next):
    """
    Middleware que agrega headers de seguridad a todas las respuestas.
    """
    response = await call_next(request)
    
    # Security headers básicos
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    
    # HSTS solo cuando se sirve por HTTPS
    if settings.COOKIE_SECURE:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    
    # La API solo devuelve JSON y archivos: no necesita cargar nada.
    # En DEBUG no se envía para que /docs funcione.
    if not settings.DEBUG:
        response.headers["Content-Security-Policy"] = (
            "default-src 'none'; frame-ancestors 'none'; "
            "base-uri 'none'; form-action 'none'"
        )
    
    # Prevenir caching de respuestas sensibles
    if request.url.path.startswith("/api/v1/auth"):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
        response.headers["Pragma"] = "no-cache"
    
    return response


def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded) -> Response:
    """
    Handler personalizado para errores de rate limit.
    """
    retry_after = exc.headers.get("Retry-After", "60") if exc.headers else "60"
    
    return JSONResponse(
        status_code=429,
        content={
            "detail": "Demasiadas solicitudes. Por favor, intenta más tarde.",
            "retry_after": retry_after
        },
        headers={"Retry-After": str(retry_after)}
    )
