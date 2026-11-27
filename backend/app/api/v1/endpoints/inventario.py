"""Inventario: zonas, stands y paquetes (gestión del administrador)."""

import uuid

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import DbSession, UsuarioActual
from app.models.enums import RolUsuario
from app.models.paquete import Paquete
from app.models.stand import Stand, Zona
from app.schemas.inventario import (
    PaqueteCreate,
    PaqueteOut,
    PaqueteStands,
    PaqueteUpdate,
    StandCreate,
    StandOut,
    StandUpdate,
    ZonaCreate,
    ZonaOut,
    ZonaUpdate,
)
from app.services import inventario_service
from app.services.inventario_service import (
    InventarioInvalidoError,
    PaqueteNoEncontradoError,
    StandNoEncontradoError,
    ZonaNoEncontradaError,
)

router = APIRouter()


def _solo_admin(usuario) -> None:
    if usuario.rol != RolUsuario.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo el administrador gestiona el inventario",
        )


# ---------------------------------------------------------------------------
# Zonas
# ---------------------------------------------------------------------------
@router.get("/zonas", response_model=list[ZonaOut], summary="Listar zonas")
def listar_zonas(usuario: UsuarioActual, db: DbSession) -> list[Zona]:
    """Lista las zonas del recinto."""
    return inventario_service.listar_zonas(db)


@router.post(
    "/zonas",
    response_model=ZonaOut,
    status_code=status.HTTP_201_CREATED,
    summary="Crear zona (admin)",
)
def crear_zona(
    datos: ZonaCreate, usuario: UsuarioActual, db: DbSession
) -> Zona:
    """Crea una zona (interior o exterior)."""
    _solo_admin(usuario)
    return inventario_service.crear_zona(db, datos)


@router.patch("/zonas/{zona_id}", response_model=ZonaOut, summary="Editar zona (admin)")
def actualizar_zona(
    zona_id: uuid.UUID,
    datos: ZonaUpdate,
    usuario: UsuarioActual,
    db: DbSession,
) -> Zona:
    """Edita una zona."""
    _solo_admin(usuario)
    try:
        zona = inventario_service.obtener_zona(db, zona_id)
        return inventario_service.actualizar_zona(db, zona, datos)
    except ZonaNoEncontradaError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


@router.delete("/zonas/{zona_id}", summary="Eliminar zona (admin)")
def eliminar_zona(
    zona_id: uuid.UUID, usuario: UsuarioActual, db: DbSession
) -> dict:
    """Elimina una zona sin stands asociados."""
    _solo_admin(usuario)
    try:
        zona = inventario_service.obtener_zona(db, zona_id)
        inventario_service.eliminar_zona(db, zona)
    except ZonaNoEncontradaError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    except InventarioInvalidoError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))
    return {"mensaje": "Zona eliminada", "zona_id": str(zona_id)}


# ---------------------------------------------------------------------------
# Stands
# ---------------------------------------------------------------------------
@router.get("/stands", response_model=list[StandOut], summary="Listar stands")
def listar_stands(
    usuario: UsuarioActual,
    db: DbSession,
    zona_id: uuid.UUID | None = Query(default=None),
    estado: str | None = Query(default=None),
    tipo: str | None = Query(default=None),
    busqueda: str | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=500, ge=1, le=1000),
) -> list[Stand]:
    """Lista stands con filtros."""
    return inventario_service.listar_stands(
        db,
        zona_id=zona_id,
        estado=estado,
        tipo=tipo,
        busqueda=busqueda,
        skip=skip,
        limit=limit,
    )


@router.post(
    "/stands",
    response_model=StandOut,
    status_code=status.HTTP_201_CREATED,
    summary="Crear stand (admin)",
)
def crear_stand(
    datos: StandCreate, usuario: UsuarioActual, db: DbSession
) -> Stand:
    """Crea un stand, cancha o espacio exterior."""
    _solo_admin(usuario)
    return inventario_service.crear_stand(db, datos)


@router.patch(
    "/stands/{stand_id}",
    response_model=StandOut,
    summary="Editar stand (admin)",
    description=(
        "Edita un stand, incluido su estado (p. ej. marcar como "
        "'no_disponible'). El cambio desde 'vendido' queda auditado."
    ),
)
def actualizar_stand(
    stand_id: uuid.UUID,
    datos: StandUpdate,
    usuario: UsuarioActual,
    db: DbSession,
) -> Stand:
    """Edita un stand."""
    _solo_admin(usuario)
    try:
        stand = inventario_service.obtener_stand(db, stand_id)
        return inventario_service.actualizar_stand(db, stand, datos)
    except StandNoEncontradoError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


@router.delete("/stands/{stand_id}", summary="Eliminar stand (admin)")
def eliminar_stand(
    stand_id: uuid.UUID, usuario: UsuarioActual, db: DbSession
) -> dict:
    """Elimina un stand sin reservas registradas."""
    _solo_admin(usuario)
    try:
        stand = inventario_service.obtener_stand(db, stand_id)
        inventario_service.eliminar_stand(db, stand)
    except StandNoEncontradoError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    except InventarioInvalidoError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))
    return {"mensaje": "Stand eliminado", "stand_id": str(stand_id)}


# ---------------------------------------------------------------------------
# Paquetes
# ---------------------------------------------------------------------------
@router.get("/paquetes", response_model=list[PaqueteOut], summary="Listar paquetes")
def listar_paquetes(
    usuario: UsuarioActual,
    db: DbSession,
    solo_activos: bool = Query(default=False),
) -> list[Paquete]:
    """Lista los paquetes comerciales."""
    return inventario_service.listar_paquetes(db, solo_activos=solo_activos)


@router.post(
    "/paquetes",
    response_model=PaqueteOut,
    status_code=status.HTTP_201_CREATED,
    summary="Crear paquete (admin)",
)
def crear_paquete(
    datos: PaqueteCreate, usuario: UsuarioActual, db: DbSession
) -> Paquete:
    """Crea un paquete comercial."""
    _solo_admin(usuario)
    return inventario_service.crear_paquete(db, datos)


@router.patch(
    "/paquetes/{paquete_id}",
    response_model=PaqueteOut,
    summary="Editar paquete (admin)",
)
def actualizar_paquete(
    paquete_id: uuid.UUID,
    datos: PaqueteUpdate,
    usuario: UsuarioActual,
    db: DbSession,
) -> Paquete:
    """Edita un paquete."""
    _solo_admin(usuario)
    try:
        paquete = inventario_service.obtener_paquete(db, paquete_id)
        return inventario_service.actualizar_paquete(db, paquete, datos)
    except PaqueteNoEncontradoError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


@router.put(
    "/paquetes/{paquete_id}/stands",
    response_model=PaqueteOut,
    summary="Asociar stands al paquete (admin)",
    description="Reemplaza la lista de stands asociados al paquete.",
)
def reemplazar_stands(
    paquete_id: uuid.UUID,
    datos: PaqueteStands,
    usuario: UsuarioActual,
    db: DbSession,
) -> Paquete:
    """Asocia stands al paquete."""
    _solo_admin(usuario)
    try:
        paquete = inventario_service.obtener_paquete(db, paquete_id)
        return inventario_service.reemplazar_stands_paquete(
            db, paquete, datos.stand_ids
        )
    except PaqueteNoEncontradoError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    except StandNoEncontradoError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


@router.delete(
    "/paquetes/{paquete_id}", summary="Eliminar paquete (admin)"
)
def eliminar_paquete(
    paquete_id: uuid.UUID, usuario: UsuarioActual, db: DbSession
) -> dict:
    """Elimina un paquete."""
    _solo_admin(usuario)
    try:
        paquete = inventario_service.obtener_paquete(db, paquete_id)
        inventario_service.eliminar_paquete(db, paquete)
    except PaqueteNoEncontradoError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    return {"mensaje": "Paquete eliminado", "paquete_id": str(paquete_id)}
