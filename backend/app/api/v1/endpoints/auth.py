"""Autenticación: inicio de sesión y usuario actual."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select

from app.api.deps import DbSession, UsuarioActual
from app.core.security import create_access_token, verify_password
from app.models.enums import EstadoUsuario
from app.models.usuario import Usuario
from app.schemas.usuario import TokenResponse, UsuarioOut

router = APIRouter()


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Iniciar sesión",
    description=(
        "Autentica con correo y contraseña (formulario OAuth2: "
        "`username` = correo, `password` = contraseña) y devuelve un JWT."
    ),
)
def login(
    formulario: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: DbSession,
) -> TokenResponse:
    """Valida credenciales y emite un token de acceso."""
    registro = db.scalar(
        select(Usuario).where(Usuario.email == formulario.username.lower())
    )

    if registro is None or not verify_password(
        formulario.password, registro.contrasena_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Correo o contraseña incorrectos",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if registro.estado != EstadoUsuario.ACTIVO.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="La cuenta no está activa. Contacta al administrador.",
        )

    token = create_access_token(
        subject=str(registro.id),
        extra_claims={"rol": registro.rol},
    )
    return TokenResponse(access_token=token)


@router.get(
    "/me",
    response_model=UsuarioOut,
    summary="Usuario autenticado",
    description="Devuelve el perfil del usuario asociado al token JWT.",
)
def usuario_actual(usuario: UsuarioActual) -> Usuario:
    """Devuelve el usuario actual."""
    return usuario
