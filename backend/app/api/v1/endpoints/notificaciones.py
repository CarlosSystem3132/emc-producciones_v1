"""Notificaciones del usuario autenticado (panel)."""

import uuid

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import DbSession, UsuarioActual
from app.models.notificacion import Notificacion
from app.schemas.reserva import NotificacionOut
from app.services import notificacion_service

router = APIRouter()


@router.get(
    "/",
    response_model=list[NotificacionOut],
    summary="Mis notificaciones",
    description="Notificaciones del usuario autenticado (más recientes primero).",
)
def listar_notificaciones(
    usuario: UsuarioActual,
    db: DbSession,
    solo_pendientes: bool = Query(default=False),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
) -> list[Notificacion]:
    """Lista las notificaciones del usuario."""
    return notificacion_service.listar_notificaciones(
        db,
        usuario.id,
        solo_pendientes=solo_pendientes,
        skip=skip,
        limit=limit,
    )


@router.post(
    "/{notificacion_id}/leer",
    response_model=NotificacionOut,
    summary="Marcar notificación como leída",
)
def marcar_leida(
    notificacion_id: uuid.UUID,
    usuario: UsuarioActual,
    db: DbSession,
) -> Notificacion:
    """Marca una notificación propia como leída."""
    notificacion = db.get(Notificacion, notificacion_id)
    if notificacion is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notificación no encontrada",
        )
    try:
        return notificacion_service.marcar_leida(db, notificacion, usuario.id)
    except PermissionError as error:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(error))
