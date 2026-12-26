"""
Proveedor de JWT para autenticación.
"""

from datetime import datetime, timedelta
from typing import Optional
import jwt
from jwt import InvalidTokenError
from pydantic import BaseModel

from ...core.config import settings


class TokenData(BaseModel):
    """Datos extraídos de un token."""
    user_id: str
    token_type: str
    exp: datetime
    session_id: Optional[str] = None
    jti: Optional[str] = None


class JWTProvider:
    """Proveedor de tokens JWT."""
    
    def __init__(
        self,
        secret_key: str = settings.SECRET_KEY,
        algorithm: str = settings.ALGORITHM,
    ):
        self.secret_key = secret_key
        self.algorithm = algorithm
    
    def create_access_token(
        self,
        user_id: str,
        session_id: str,
        expires_delta: Optional[timedelta] = None,
    ) -> str:
        """
        Crea un token de acceso.
        
        Args:
            user_id: ID del usuario.
            session_id: Sesión a la que pertenece.
            expires_delta: Tiempo de expiración personalizado.
            
        Returns:
            Token JWT.
        """
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(
                minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
            )
        
        to_encode = {
            "sub": user_id,
            "exp": expire,
            "iat": datetime.utcnow(),
            "type": "access",
            "sid": session_id,
        }
        
        return jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
    
    def create_refresh_token(
        self,
        user_id: str,
        session_id: str,
        jti: str,
        expires_delta: Optional[timedelta] = None,
    ) -> str:
        """
        Crea un token de refresco.
        
        Args:
            user_id: ID del usuario.
            session_id: Sesión a la que pertenece.
            expires_delta: Tiempo de expiración personalizado.
            
        Returns:
            Token JWT de refresco.
        """
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(
                days=settings.REFRESH_TOKEN_EXPIRE_DAYS
            )
        
        to_encode = {
            "sub": user_id,
            "exp": expire,
            "iat": datetime.utcnow(),
            "type": "refresh",
            "sid": session_id,
            "jti": jti,  # solo vale el último emitido para la sesión
        }
        
        return jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
    
    def verify_token(self, token: str, allow_expired: bool = False) -> Optional[TokenData]:
        """
        Verifica y decodifica un token.
        
        Args:
            token: Token JWT a verificar.
            allow_expired: Acepta tokens caducados (solo para cerrar sesión).
            
        Returns:
            Datos del token o None si es inválido.
        """
        try:
            payload = jwt.decode(
                token,
                self.secret_key,
                algorithms=[self.algorithm],
                options={"verify_exp": not allow_expired},
            )
            
            user_id = payload.get("sub")
            token_type = payload.get("type")
            exp = payload.get("exp")
            
            if user_id is None:
                return None
            
            return TokenData(
                user_id=user_id,
                token_type=token_type or "access",
                exp=datetime.fromtimestamp(exp) if exp else datetime.utcnow(),
                session_id=payload.get("sid"),
                jti=payload.get("jti"),
            )
            
        except InvalidTokenError:
            return None
    
    def verify_access_token(self, token: str) -> Optional[TokenData]:
        """
        Verifica que sea un token de acceso válido.
        
        Args:
            token: Token a verificar.
            
        Returns:
            Datos del token o None si es inválido.
        """
        token_data = self.verify_token(token)
        
        if token_data and token_data.token_type == "access":  # noqa: S105 — JWT typ claim
            return token_data
        
        return None
    
    def verify_refresh_token(self, token: str) -> Optional[TokenData]:
        """
        Verifica que sea un token de refresco válido.
        
        Args:
            token: Token a verificar.
            
        Returns:
            Datos del token o None si es inválido.
        """
        token_data = self.verify_token(token)
        
        if token_data and token_data.token_type == "refresh":  # noqa: S105 — JWT typ claim
            return token_data
        
        return None
