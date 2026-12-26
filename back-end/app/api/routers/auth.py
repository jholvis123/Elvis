"""
Router de autenticación.
Implementa autenticación segura con cookies HttpOnly.
"""

from fastapi import APIRouter, Depends, HTTPException, status, Request, Response, Body
from sqlalchemy.orm import Session

from ...application.dto.user_dto import (
    UserCreateDTO,
    UserResponseDTO,
    UserLoginDTO,
    TokenDTO,
    AuthStatusDTO,
    RefreshRequestDTO,
)
from ...core.database import get_db
from ...core.security import get_password_hash, verify_login
from ...core.config import settings
from ...domain.entities.user import User
from ...domain.repositories.user_repo import UserRepository
from ...domain.services.auth_service import AuthService
from ..dependencies import (
    get_user_repository,
    get_auth_service,
    get_jwt_provider,
    get_current_user,
    get_cookie_service,
    get_csrf_service,
    get_session_service,
)
from ...infrastructure.security.jwt_provider import JWTProvider
from ...infrastructure.security.cookie_service import CookieService
from ...infrastructure.security.csrf_service import CSRFService
from ...core.security_middleware import RATE_LIMITS, limiter
from ...domain.services.session_service import SessionService

router = APIRouter(prefix="/auth", tags=["Authentication"])

# OAuth token_type value (not a secret) — bandit S105 false positive
_TOKEN_TYPE_BEARER = "bearer"  # noqa: S105


@router.post("/register", response_model=UserResponseDTO, status_code=status.HTTP_201_CREATED)
@limiter.limit(RATE_LIMITS["register"])
async def register(
    request: Request,
    data: UserCreateDTO,
    user_repo: UserRepository = Depends(get_user_repository),
    auth_service: AuthService = Depends(get_auth_service),
):
    """Registra un nuevo usuario."""
    if not settings.ALLOW_PUBLIC_REGISTER:
        # Personal portfolio: public signup closed by default (use create_admin.py).
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Public registration is disabled",
        )
    # Validar datos
    errors = auth_service.validate_registration(data.email, data.username)
    if errors:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=errors,
        )
    
    # Crear usuario
    user = User(
        email=data.email,
        username=data.username,
        hashed_password=get_password_hash(data.password),
    )
    
    saved_user = user_repo.save(user)
    
    return UserResponseDTO(
        id=saved_user.id,
        email=saved_user.email,
        username=saved_user.username,
        is_active=saved_user.is_active,
        is_admin=saved_user.is_admin,
        created_at=saved_user.created_at,
    )


@router.post("/login", response_model=AuthStatusDTO, response_model_exclude_none=True)
@limiter.limit(RATE_LIMITS["login"])
async def login(
    request: Request,
    response: Response,
    data: UserLoginDTO,
    user_repo: UserRepository = Depends(get_user_repository),
    auth_service: AuthService = Depends(get_auth_service),
    jwt_provider: JWTProvider = Depends(get_jwt_provider),
    cookie_service: CookieService = Depends(get_cookie_service),
    csrf_service: CSRFService = Depends(get_csrf_service),
    session_service: SessionService = Depends(get_session_service),
):
    """
    Inicia sesión.

    - Siempre emite cookies HttpOnly (access/refresh/csrf) para same-origin.
    - Si `token_in_body=true`, también devuelve access_token + refresh_token
      en el JSON para Authorization: Bearer (GitHub Pages → Render).
    """
    # Buscar usuario
    user = user_repo.get_by_email(data.email)
    
    password_ok = verify_login(data.password, user.hashed_password if user else None)
    if not user or not password_ok:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    
    if not auth_service.can_login(user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )
    
    # Generar tokens
    session = session_service.open(user.id)
    access_token = jwt_provider.create_access_token(str(user.id), str(session.id))
    refresh_token = jwt_provider.create_refresh_token(
        str(user.id), str(session.id), session.refresh_jti
    )
    csrf_token = csrf_service.generate_token(str(user.id))
    
    # Cookies para same-origin (local/docker). Cross-origin puede ignorarlas.
    cookie_service.set_access_token_cookie(response, access_token)
    cookie_service.set_refresh_token_cookie(response, refresh_token)
    cookie_service.set_csrf_token_cookie(response, csrf_token)

    payload = AuthStatusDTO(
        authenticated=True,
        user=UserResponseDTO(
            id=user.id,
            email=user.email,
            username=user.username,
            is_active=user.is_active,
            is_admin=user.is_admin,
            created_at=user.created_at,
        ),
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )
    if data.token_in_body:
        payload.access_token = access_token
        payload.refresh_token = refresh_token
        payload.token_type = _TOKEN_TYPE_BEARER
    return payload


@router.post("/refresh", response_model=AuthStatusDTO, response_model_exclude_none=True)
@limiter.limit(RATE_LIMITS["refresh"])
async def refresh_token(
    request: Request,
    response: Response,
    data: RefreshRequestDTO = Body(default_factory=RefreshRequestDTO),
    jwt_provider: JWTProvider = Depends(get_jwt_provider),
    user_repo: UserRepository = Depends(get_user_repository),
    cookie_service: CookieService = Depends(get_cookie_service),
    csrf_service: CSRFService = Depends(get_csrf_service),
    session_service: SessionService = Depends(get_session_service),
):
    """
    Refresca tokens.

    Fuente del refresh (en orden): body.refresh_token, luego cookie.
    Con token_in_body=true también devuelve JWT en el JSON (Pages Bearer).
    Siempre rota cookies para same-origin.
    """
    refresh_token_value = data.refresh_token or cookie_service.get_refresh_token_from_cookie(
        request
    )

    if not refresh_token_value:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No refresh token provided",
        )
    
    token_data = jwt_provider.verify_refresh_token(refresh_token_value)
    
    if not token_data:
        # Limpiar cookies si el token es inválido
        cookie_service.clear_auth_cookies(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )
    
    # Verificar que el usuario existe
    from uuid import UUID
    user = user_repo.get_by_id(UUID(token_data.user_id))
    
    if not user or not user.is_active:
        cookie_service.clear_auth_cookies(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )
    
    # Rotar access, refresh y CSRF. Tokens solo en cookies HttpOnly.
    session = session_service.renew(
        token_data.session_id, token_data.user_id, token_data.jti
    )
    if session is None:
        cookie_service.clear_auth_cookies(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )
    access_token = jwt_provider.create_access_token(str(user.id), str(session.id))
    new_refresh_token = jwt_provider.create_refresh_token(
        str(user.id), str(session.id), session.refresh_jti
    )
    csrf_token = csrf_service.generate_token(str(user.id))
    
    cookie_service.set_access_token_cookie(response, access_token)
    cookie_service.set_refresh_token_cookie(response, new_refresh_token)
    cookie_service.set_csrf_token_cookie(response, csrf_token)

    payload = AuthStatusDTO(
        authenticated=True,
        user=UserResponseDTO(
            id=user.id,
            email=user.email,
            username=user.username,
            is_active=user.is_active,
            is_admin=user.is_admin,
            created_at=user.created_at,
        ),
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )
    if data.token_in_body:
        payload.access_token = access_token
        payload.refresh_token = new_refresh_token
        payload.token_type = _TOKEN_TYPE_BEARER
    return payload


@router.post("/logout")
async def logout(
    request: Request,
    response: Response,
    jwt_provider: JWTProvider = Depends(get_jwt_provider),
    cookie_service: CookieService = Depends(get_cookie_service),
    session_service: SessionService = Depends(get_session_service),
):
    """
    Cierra sesión: la anula en el servidor y limpia las cookies.

    Acepta tokens caducados: salir tiene que funcionar siempre.
    """
    scheme, _, bearer = (request.headers.get("Authorization") or "").partition(" ")
    candidates = (
        bearer.strip() if scheme.lower() == "bearer" else None,
        cookie_service.get_access_token_from_cookie(request),
        cookie_service.get_refresh_token_from_cookie(request),
    )
    for token in filter(None, candidates):
        token_data = jwt_provider.verify_token(token, allow_expired=True)
        if token_data:
            session_service.close(token_data.session_id)

    cookie_service.clear_auth_cookies(response)
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserResponseDTO)
async def get_me(
    current_user: User = Depends(get_current_user),
):
    """Obtiene el perfil del usuario autenticado."""
    return UserResponseDTO(
        id=current_user.id,
        email=current_user.email,
        username=current_user.username,
        is_active=current_user.is_active,
        is_admin=current_user.is_admin,
        created_at=current_user.created_at,
    )
