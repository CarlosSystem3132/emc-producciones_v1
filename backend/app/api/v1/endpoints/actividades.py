"""Historial de actividades del CRM (empresas y leads)."""

import uuid

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import DbSession, UsuarioActual
from app.models.actividad import Actividad
from app.schemas.lead import ActividadCreate, ActividadOut
from app.services import lead_service
from app.services.lead_service import ActividadInvalidaError

router = APIRouter()


@router.get(
    "/",
    response_model=list[ActividadOut],
    summary="Historial de actividades",
    description=(
        "Devuelve el historial de una empresa o un lead "
        "(llamadas, notas, correos, WhatsApp, reuniones y cambios de estado)."
    ),
)
def listar_actividades(
    usuario: UsuarioActual,
    db: DbSession,
    empresa_id: uuid.UUID | None = Query(default=None),
    lead_id: uuid.UUID | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=200, ge=1, le=500),
) -> list[Actividad]:
    """Lista el historial de actividades."""
    try:
        return lead_service.listar_actividades(
            db, usuario, empresa_id=empresa_id, lead_id=lead_id, skip=skip, limit=limit
        )
    except ActividadInvalidaError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.post(
    "/",
    response_model=ActividadOut,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar actividad",
    description=(
        "Registra una actividad (llamada, nota, correo, WhatsApp, reunión) "
        "en el historial de una empresa o un lead."
    ),
)
def crear_actividad(
    datos: ActividadCreate,
    usuario: UsuarioActual,
    db: DbSession,
) -> Actividad:
    """Registra una actividad en el historial."""
    try:
        return lead_service.crear_actividad(db, datos, usuario)
    except ActividadInvalidaError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))
