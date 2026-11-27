"""Reservas de stands: confirmación, extensión, venta y liberación.

El registro público de reservas está en `/publico/reservas`; aquí se
gestionan las reservas desde el panel (ejecutivo y administrador).
"""

import uuid

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import DbSession, UsuarioActual
from app.models.enums import RolUsuario
from app.models.reserva import Reserva
from app.schemas.reserva import (
    ReservaCancelar,
    ReservaExtender,
    ReservaOut,
    ReservaVender,
)
from app.services import reserva_service
from app.services.reserva_service import (
    ReservaInvalidaError,
    ReservaNoEncontradaError,
)

router = APIRouter()


def _obtener_propia(db: DbSession, reserva_id: uuid.UUID, usuario) -> Reserva:
    """Obtiene una reserva verificando que el usuario sea responsable."""
    try:
        reserva = reserva_service.obtener_reserva(db, reserva_id)
    except ReservaNoEncontradaError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    if usuario.rol not in ("admin", "presidencia") and not reserva_service.es_responsable(
        reserva, usuario
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reserva no encontrada")
    return reserva


@router.get(
    "/",
    response_model=list[ReservaOut],
    summary="Listar reservas",
    description=(
        "Lista reservas con filtros. El ejecutivo ve solo las suyas; "
        "admin y presidencia ven todas."
    ),
)
def listar_reservas(
    usuario: UsuarioActual,
    db: DbSession,
    estado: str | None = Query(default=None),
    stand_id: uuid.UUID | None = Query(default=None),
    empresa_id: uuid.UUID | None = Query(default=None),
    solo_mias: bool = Query(default=False),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[Reserva]:
    """Lista reservas."""
    return reserva_service.listar_reservas(
        db,
        usuario,
        estado=estado,
        stand_id=stand_id,
        empresa_id=empresa_id,
        solo_mias=solo_mias,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{reserva_id}",
    response_model=ReservaOut,
    summary="Obtener reserva",
)
def obtener_reserva(
    reserva_id: uuid.UUID,
    usuario: UsuarioActual,
    db: DbSession,
) -> Reserva:
    """Obtiene una reserva."""
    return _obtener_propia(db, reserva_id, usuario)


@router.post(
    "/{reserva_id}/confirmar",
    response_model=ReservaOut,
    summary="Confirmar reserva",
    description=(
        "Confirma la reserva (negociación activa) y detiene el conteo "
        "de 30 minutos. El stand pasa a 'reservado'."
    ),
)
def confirmar_reserva(
    reserva_id: uuid.UUID,
    usuario: UsuarioActual,
    db: DbSession,
) -> Reserva:
    """Confirma una reserva temporal."""
    reserva = _obtener_propia(db, reserva_id, usuario)
    try:
        return reserva_service.confirmar_reserva(db, reserva, usuario)
    except ReservaInvalidaError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))


@router.post(
    "/{reserva_id}/extender",
    response_model=ReservaOut,
    summary="Extender reserva",
    description=(
        "Extiende la reserva 30 o 60 minutos (una sola vez, con motivo)."
    ),
)
def extender_reserva(
    reserva_id: uuid.UUID,
    datos: ReservaExtender,
    usuario: UsuarioActual,
    db: DbSession,
) -> Reserva:
    """Extiende una reserva con negociación activa."""
    reserva = _obtener_propia(db, reserva_id, usuario)
    try:
        return reserva_service.extender_reserva(db, reserva, datos, usuario)
    except ReservaInvalidaError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))


@router.post(
    "/{reserva_id}/vender",
    response_model=ReservaOut,
    summary="Registrar venta",
    description="Confirma la venta del stand. El stand pasa a 'vendido'.",
)
def vender_reserva(
    reserva_id: uuid.UUID,
    datos: ReservaVender,
    usuario: UsuarioActual,
    db: DbSession,
) -> Reserva:
    """Registra la venta de un stand."""
    reserva = _obtener_propia(db, reserva_id, usuario)
    try:
        return reserva_service.vender_reserva(db, reserva, datos, usuario)
    except ReservaInvalidaError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))


@router.post(
    "/{reserva_id}/cancelar",
    response_model=ReservaOut,
    summary="Cancelar reserva",
    description="Cancela la reserva y libera el stand.",
)
def cancelar_reserva(
    reserva_id: uuid.UUID,
    datos: ReservaCancelar,
    usuario: UsuarioActual,
    db: DbSession,
) -> Reserva:
    """Cancela una reserva."""
    reserva = _obtener_propia(db, reserva_id, usuario)
    try:
        return reserva_service.cancelar_reserva(db, reserva, datos, usuario)
    except ReservaInvalidaError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))


@router.post(
    "/liberar-expiradas",
    summary="Liberar reservas expiradas",
    description=(
        "Libera las reservas con bloqueo vencido. Se ejecuta automáticamente "
        "cada minuto; este endpoint permite forzarlo (admin o n8n)."
    ),
)
def liberar_expiradas(
    usuario: UsuarioActual,
    db: DbSession,
) -> dict:
    """Fuerza la liberación de reservas expiradas."""
    if usuario.rol not in (RolUsuario.ADMIN.value,):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo el administrador puede forzar la liberación",
        )
    cantidad = reserva_service.liberar_expiradas(db)
    return {"reservas_liberadas": cantidad}
