"""Campañas de difusión comercial (con revisión humana obligatoria)."""

import uuid

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import DbSession, UsuarioActual
from app.models.comunicacion import Campana
from app.models.enums import RolUsuario
from app.schemas.comunicacion import (
    CampanaCreate,
    CampanaEnvioResultado,
    CampanaOut,
    CampanaUpdate,
)
from app.services import campana_service
from app.services.campana_service import (
    CampanaInvalidaError,
    CampanaNoEncontradaError,
)
from app.services.plantilla_service import PlantillaNoEncontradaError

router = APIRouter()


def _solo_admin(usuario) -> None:
    if usuario.rol != RolUsuario.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo el administrador gestiona las campañas",
        )


@router.get("/", response_model=list[CampanaOut], summary="Listar campañas")
def listar_campanas(
    usuario: UsuarioActual,
    db: DbSession,
    estado: str | None = Query(default=None),
) -> list[Campana]:
    """Lista las campañas de difusión."""
    return campana_service.listar_campanas(db, estado=estado)


@router.post(
    "/",
    response_model=CampanaOut,
    status_code=status.HTTP_201_CREATED,
    summary="Crear campaña (admin)",
    description=(
        "Crea la campaña en borrador. Segmentos: `todos`, `leads:<estado>`, "
        "`empresas:<rubro>`."
    ),
)
def crear_campana(
    datos: CampanaCreate, usuario: UsuarioActual, db: DbSession
) -> Campana:
    """Crea una campaña en borrador."""
    _solo_admin(usuario)
    try:
        return campana_service.crear_campana(db, datos, usuario)
    except PlantillaNoEncontradaError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


@router.get("/{campana_id}", response_model=CampanaOut, summary="Obtener campaña")
def obtener_campana(
    campana_id: uuid.UUID, usuario: UsuarioActual, db: DbSession
) -> Campana:
    """Obtiene una campaña."""
    try:
        return campana_service.obtener_campana(db, campana_id)
    except CampanaNoEncontradaError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


@router.patch(
    "/{campana_id}", response_model=CampanaOut, summary="Editar campaña (admin)"
)
def actualizar_campana(
    campana_id: uuid.UUID,
    datos: CampanaUpdate,
    usuario: UsuarioActual,
    db: DbSession,
) -> Campana:
    """Edita una campaña (solo borradores)."""
    _solo_admin(usuario)
    try:
        campana = campana_service.obtener_campana(db, campana_id)
        return campana_service.actualizar_campana(db, campana, datos)
    except CampanaNoEncontradaError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    except CampanaInvalidaError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))


@router.delete("/{campana_id}", summary="Eliminar campaña (admin)")
def eliminar_campana(
    campana_id: uuid.UUID, usuario: UsuarioActual, db: DbSession
) -> dict:
    """Elimina una campaña en borrador."""
    _solo_admin(usuario)
    try:
        campana = campana_service.obtener_campana(db, campana_id)
        campana_service.eliminar_campana(db, campana)
    except CampanaNoEncontradaError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    except CampanaInvalidaError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))
    return {"mensaje": "Campaña eliminada", "campana_id": str(campana_id)}


@router.post(
    "/{campana_id}/aprobar",
    response_model=CampanaOut,
    summary="Aprobar campaña (revisión humana)",
    description=(
        "Aprueba una campaña en borrador. La aprobación humana es "
        "obligatoria antes de cualquier envío (Decisión 4)."
    ),
)
def aprobar_campana(
    campana_id: uuid.UUID, usuario: UsuarioActual, db: DbSession
) -> Campana:
    """Aprueba una campaña."""
    _solo_admin(usuario)
    try:
        campana = campana_service.obtener_campana(db, campana_id)
        return campana_service.aprobar_campana(db, campana, usuario)
    except CampanaNoEncontradaError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    except CampanaInvalidaError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))


@router.post(
    "/{campana_id}/enviar",
    response_model=CampanaEnvioResultado,
    summary="Enviar campaña aprobada",
    description=(
        "Envía la campaña a los destinatarios del segmento respetando el "
        "límite diario y el control de frecuencia."
    ),
)
def enviar_campana(
    campana_id: uuid.UUID, usuario: UsuarioActual, db: DbSession
) -> CampanaEnvioResultado:
    """Ejecuta el envío de una campaña aprobada."""
    _solo_admin(usuario)
    try:
        campana = campana_service.obtener_campana(db, campana_id)
        return campana_service.enviar_campana(db, campana, usuario)
    except CampanaNoEncontradaError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    except CampanaInvalidaError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))
