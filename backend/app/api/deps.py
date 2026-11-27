"""Dependencias compartidas de la API: sesión, autenticación y roles."""

import uuid
from typing import Annotated

import jwt as pyjwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.enums import RolUsuario, EstadoUsuario
from app.models.usuario import Usuario

# Sesión de base de datos inyectable.
DbSession = Annotated[Session, Depends(get_db)]

# Esquema OAuth2 para el endpoint de login (Swagger incluye candado).
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def get_usuario_actual(
    db: DbSession, token: str = Depends(oauth2_scheme)
) -> Usuario:
    """Obtiene el usuario autenticado a partir del token JWT.

    Lanza 401 si el token es inválido, el usuario no existe o su cuenta
    no está activa.
    """
    credenciales_invalidas = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Credenciales inválidas",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(token)
    except pyjwt.PyJWTError:
        raise credenciales_invalidas

    sub = payload.get("sub")
    if not sub:
        raise credenciales_invalidas

    try:
        usuario_id = uuid.UUID(sub)
    except ValueError:
        raise credenciales_invalidas

    usuario = db.get(Usuario, usuario_id)
    if usuario is None or usuario.estado != EstadoUsuario.ACTIVO.value:
        raise credenciales_invalidas

    return usuario


# Usuario autenticado inyectable.
UsuarioActual = Annotated[Usuario, Depends(get_usuario_actual)]


def require_roles(*roles: RolUsuario):
    """Restringe el acceso a usuarios con alguno de los roles indicados.

    Uso: `Depends(require_roles(RolUsuario.ADMIN))`
    """
    permitidos = {rol.value for rol in roles}

    def verificador(usuario: UsuarioActual) -> Usuario:
        if usuario.rol not in permitidos:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permisos para esta operación",
            )
        return usuario

    return verificador


# Atajos frecuentes.
SoloAdmin = Annotated[
    Usuario, Depends(require_roles(RolUsuario.ADMIN))
]
