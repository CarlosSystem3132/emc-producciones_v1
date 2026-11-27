"""Leads y oportunidades comerciales."""

import uuid

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import DbSession, UsuarioActual
from app.models.enums import RolUsuario
from app.models.lead import Lead
from app.schemas.lead import (
    LeadAsignacion,
    LeadCreate,
    LeadEstadoCambio,
    LeadOut,
    LeadUpdate,
)
from app.services import lead_service
from app.services.lead_service import (
    LeadNoEncontradoError,
    PermisoError,
)

router = APIRouter()


@router.get(
    "/",
    response_model=list[LeadOut],
    summary="Listar leads",
    description=(
        "Lista leads con filtros. El ejecutivo solo ve los suyos y los de "
        "sus empresas; admin y presidencia ven todos."
    ),
)
def listar_leads(
    usuario: UsuarioActual,
    db: DbSession,
    estado: str | None = Query(default=None),
    prioridad: str | None = Query(default=None, description="alta | media | baja"),
    empresa_id: uuid.UUID | None = Query(default=None),
    ejecutivo_id: uuid.UUID | None = Query(default=None, description="Filtro (admin/presidencia)"),
    busqueda: str | None = Query(default=None),
    incluir_inactivos: bool = Query(default=False),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[Lead]:
    """Lista leads según el rol del usuario."""
    return lead_service.listar_leads(
        db,
        usuario,
        estado=estado,
        prioridad=prioridad,
        empresa_id=empresa_id,
        ejecutivo_id=ejecutivo_id,
        busqueda=busqueda,
        incluir_inactivos=incluir_inactivos,
        skip=skip,
        limit=limit,
    )


@router.post(
    "/",
    response_model=LeadOut,
    status_code=status.HTTP_201_CREATED,
    summary="Crear lead",
    description=(
        "Crea una oportunidad comercial. El ejecutivo queda asignado "
        "automáticamente; el administrador puede indicar `ejecutivo_id`."
    ),
)
def crear_lead(
    datos: LeadCreate,
    usuario: UsuarioActual,
    db: DbSession,
) -> Lead:
    """Crea un lead."""
    if usuario.rol == RolUsuario.PRESIDENCIA.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Presidencia no registra leads",
        )
    try:
        return lead_service.crear_lead(db, datos, usuario)
    except PermisoError as error:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(error))


@router.get(
    "/{lead_id}",
    response_model=LeadOut,
    summary="Obtener lead",
)
def obtener_lead(
    lead_id: uuid.UUID,
    usuario: UsuarioActual,
    db: DbSession,
) -> Lead:
    """Obtiene un lead visible para el usuario."""
    try:
        return lead_service.obtener_lead(db, lead_id, usuario)
    except LeadNoEncontradoError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


@router.patch(
    "/{lead_id}",
    response_model=LeadOut,
    summary="Editar lead",
    description=(
        "Edita los datos del lead. El estado no se edita aquí: usa "
        "`POST /leads/{id}/estado` para mantener el historial."
    ),
)
def actualizar_lead(
    lead_id: uuid.UUID,
    datos: LeadUpdate,
    usuario: UsuarioActual,
    db: DbSession,
) -> Lead:
    """Edita un lead."""
    try:
        lead = lead_service.obtener_lead(db, lead_id, usuario)
        return lead_service.actualizar_lead(db, lead, datos, usuario)
    except LeadNoEncontradoError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    except PermisoError as error:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(error))


@router.post(
    "/{lead_id}/estado",
    response_model=LeadOut,
    summary="Cambiar estado del lead",
    description=(
        "Cambia el estado comercial del lead y registra la actividad en el "
        "historial (tipo `cambio_estado`)."
    ),
)
def cambiar_estado(
    lead_id: uuid.UUID,
    datos: LeadEstadoCambio,
    usuario: UsuarioActual,
    db: DbSession,
) -> Lead:
    """Cambia el estado de un lead con trazabilidad."""
    try:
        lead = lead_service.obtener_lead(db, lead_id, usuario)
        return lead_service.cambiar_estado(db, lead, datos, usuario)
    except LeadNoEncontradoError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


@router.post(
    "/{lead_id}/asignar",
    response_model=LeadOut,
    summary="Asignar lead a un ejecutivo",
    description="Solo el administrador puede distribuir oportunidades.",
)
def asignar_lead(
    lead_id: uuid.UUID,
    datos: LeadAsignacion,
    usuario: UsuarioActual,
    db: DbSession,
) -> Lead:
    """Asigna (o reasigna) el ejecutivo responsable de un lead."""
    if usuario.rol != RolUsuario.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo el administrador puede asignar leads",
        )
    try:
        lead = lead_service.obtener_lead(db, lead_id, usuario)
        actualizacion = LeadUpdate(ejecutivo_id=datos.ejecutivo_id)
        return lead_service.actualizar_lead(db, lead, actualizacion, usuario)
    except LeadNoEncontradoError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


@router.delete(
    "/{lead_id}",
    summary="Desactivar lead",
    description="Soft delete: el lead queda inactivo y se conserva el historial.",
)
def desactivar_lead(
    lead_id: uuid.UUID,
    usuario: UsuarioActual,
    db: DbSession,
) -> dict:
    """Desactiva un lead (no se elimina físicamente)."""
    try:
        lead = lead_service.obtener_lead(db, lead_id, usuario)
    except LeadNoEncontradoError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    lead_service.desactivar_lead(db, lead)
    return {"mensaje": "Lead desactivado", "lead_id": str(lead_id)}
