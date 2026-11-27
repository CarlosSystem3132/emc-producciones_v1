"""Perfil propio del usuario autenticado (ejecutivos y demás roles).

El ejecutivo puede editar únicamente su propio perfil y no puede
cambiar su rol, estado ni permisos (`docs/02`, `docs/08`).
"""

from fastapi import APIRouter, HTTPException, status

from app.api.deps import DbSession, UsuarioActual
from app.models.usuario import Usuario
from app.schemas.usuario import ContrasenaCambio, PerfilUpdate, UsuarioOut
from app.services import usuario_service
from app.services.usuario_service import ContrasenaInvalidaError

router = APIRouter()


@router.get(
    "/",
    response_model=UsuarioOut,
    summary="Ver mi perfil",
)
def ver_perfil(usuario: UsuarioActual) -> Usuario:
    """Devuelve el perfil del usuario autenticado."""
    return usuario


@router.patch(
    "/",
    response_model=UsuarioOut,
    summary="Editar mi perfil",
    description=(
        "Actualiza nombre, contacto, cargo, experiencia, especialidad, "
        "foto y/o contraseña. No permite cambiar rol ni estado."
    ),
)
def editar_perfil(
    datos: PerfilUpdate,
    usuario: UsuarioActual,
    db: DbSession,
) -> Usuario:
    """Actualiza el perfil propio del usuario autenticado."""
    return usuario_service.actualizar_perfil(db, usuario, datos)


@router.post(
    "/cambiar-contrasena",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Cambiar mi contraseña",
)
def cambiar_contrasena(
    datos: ContrasenaCambio,
    usuario: UsuarioActual,
    db: DbSession,
) -> None:
    """Cambia la contraseña del usuario autenticado."""
    try:
        usuario_service.cambiar_contrasena(db, usuario, datos)
    except ContrasenaInvalidaError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)
        )
