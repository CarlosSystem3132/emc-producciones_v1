"""Gestión de usuarios y ejecutivos (solo administrador)."""

import uuid

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import DbSession, SoloAdmin
from app.models.usuario import Usuario
from app.schemas.usuario import (
    ContrasenaReset,
    UsuarioCreate,
    UsuarioOut,
    UsuarioUpdate,
)
from app.services import usuario_service
from app.services.usuario_service import EmailDuplicadoError, UsuarioNoEncontradoError

router = APIRouter()


@router.get(
    "/",
    response_model=list[UsuarioOut],
    summary="Listar usuarios",
    description="Lista usuarios con filtros por rol, estado y búsqueda de texto.",
)
def listar_usuarios(
    admin: SoloAdmin,
    db: DbSession,
    rol: str | None = Query(default=None, description="admin | ejecutivo | presidencia"),
    estado: str | None = Query(default=None, description="activo | bloqueado | inactivo"),
    busqueda: str | None = Query(default=None, description="Nombre, correo o especialidad"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[Usuario]:
    """Lista usuarios (solo administrador)."""
    return usuario_service.listar_usuarios(
        db, rol=rol, estado=estado, busqueda=busqueda, skip=skip, limit=limit
    )


@router.post(
    "/",
    response_model=UsuarioOut,
    status_code=status.HTTP_201_CREATED,
    summary="Crear usuario",
    description="Crea un ejecutivo de ventas, usuario de presidencia o admin.",
)
def crear_usuario(
    datos: UsuarioCreate,
    admin: SoloAdmin,
    db: DbSession,
) -> Usuario:
    """Crea un usuario (solo administrador)."""
    try:
        return usuario_service.crear_usuario(db, datos, creado_por=admin.id)
    except EmailDuplicadoError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(error)
        )


@router.get(
    "/{usuario_id}",
    response_model=UsuarioOut,
    summary="Obtener usuario",
)
def obtener_usuario(
    usuario_id: uuid.UUID,
    admin: SoloAdmin,
    db: DbSession,
) -> Usuario:
    """Obtiene un usuario por id (solo administrador)."""
    try:
        return usuario_service.obtener_usuario(db, usuario_id)
    except UsuarioNoEncontradoError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


@router.patch(
    "/{usuario_id}",
    response_model=UsuarioOut,
    summary="Editar usuario",
    description=(
        "Edita los datos de un usuario, incluidos rol y estado "
        "(bloquear, desactivar o reactivar)."
    ),
)
def actualizar_usuario(
    usuario_id: uuid.UUID,
    datos: UsuarioUpdate,
    admin: SoloAdmin,
    db: DbSession,
) -> Usuario:
    """Edita un usuario (solo administrador)."""
    try:
        usuario = usuario_service.obtener_usuario(db, usuario_id)
    except UsuarioNoEncontradoError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))

    try:
        return usuario_service.actualizar_usuario(db, usuario, datos)
    except EmailDuplicadoError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))


@router.post(
    "/{usuario_id}/restablecer-contrasena",
    response_model=UsuarioOut,
    summary="Restablecer contraseña",
    description="Asigna una contraseña nueva al usuario (solo administrador).",
)
def restablecer_contrasena(
    usuario_id: uuid.UUID,
    datos: ContrasenaReset,
    admin: SoloAdmin,
    db: DbSession,
) -> Usuario:
    """Restablece la contraseña de un usuario (solo administrador)."""
    try:
        usuario = usuario_service.obtener_usuario(db, usuario_id)
    except UsuarioNoEncontradoError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    return usuario_service.restablecer_contrasena(db, usuario, datos.contrasena)


@router.delete(
    "/{usuario_id}",
    summary="Eliminar usuario",
    description=(
        "Elimina el usuario si no tiene registros asociados. Si los tiene, "
        "se desactiva (estado `inactivo`) para conservar la trazabilidad."
    ),
)
def eliminar_usuario(
    usuario_id: uuid.UUID,
    admin: SoloAdmin,
    db: DbSession,
) -> dict:
    """Elimina o desactiva un usuario (solo administrador)."""
    try:
        usuario = usuario_service.obtener_usuario(db, usuario_id)
    except UsuarioNoEncontradoError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))

    eliminado, mensaje = usuario_service.eliminar_usuario(db, usuario)
    return {
        "eliminado_fisicamente": eliminado,
        "mensaje": mensaje,
        "usuario_id": str(usuario_id),
    }
