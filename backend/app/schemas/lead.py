"""Esquemas Pydantic de leads y actividades del CRM."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import EstadoLead, PrioridadLead, TipoActividad


# ---------------------------------------------------------------------------
# Leads
# ---------------------------------------------------------------------------
class LeadCreate(BaseModel):
    """Alta de lead / oportunidad comercial."""

    empresa_id: uuid.UUID
    contacto_id: uuid.UUID | None = None
    origen: str | None = Field(default=None, max_length=30)
    rubro: str | None = Field(default=None, max_length=120)
    interes: str | None = Field(default=None, max_length=30)
    prioridad: PrioridadLead | None = None
    paquete_interes_id: uuid.UUID | None = None
    stand_interes_id: uuid.UUID | None = None
    estado: EstadoLead = EstadoLead.PROSPECTO
    proxima_accion: str | None = None
    fecha_proxima_accion: datetime | None = None
    # Solo el administrador puede asignar a otro ejecutivo.
    ejecutivo_id: uuid.UUID | None = None


class LeadUpdate(BaseModel):
    """Edición de lead.

    El estado no se edita aquí: se cambia con `/leads/{id}/estado`
    para garantizar la trazabilidad del historial.
    """

    contacto_id: uuid.UUID | None = None
    origen: str | None = Field(default=None, max_length=30)
    rubro: str | None = Field(default=None, max_length=120)
    interes: str | None = Field(default=None, max_length=30)
    prioridad: PrioridadLead | None = None
    paquete_interes_id: uuid.UUID | None = None
    stand_interes_id: uuid.UUID | None = None
    proxima_accion: str | None = None
    fecha_proxima_accion: datetime | None = None
    ejecutivo_id: uuid.UUID | None = None


class LeadOut(BaseModel):
    """Representación pública de un lead."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    empresa_id: uuid.UUID
    contacto_id: uuid.UUID | None = None
    ejecutivo_id: uuid.UUID | None = None
    origen: str | None = None
    rubro: str | None = None
    interes: str | None = None
    prioridad: PrioridadLead | None = None
    paquete_interes_id: uuid.UUID | None = None
    stand_interes_id: uuid.UUID | None = None
    estado: EstadoLead
    proxima_accion: str | None = None
    fecha_proxima_accion: datetime | None = None
    activo: bool = True
    created_at: datetime


class LeadEstadoCambio(BaseModel):
    """Cambio de estado de un lead con motivo opcional."""

    estado: EstadoLead
    motivo: str | None = Field(default=None, max_length=500)


class LeadAsignacion(BaseModel):
    """Asignación de un lead a un ejecutivo (solo administrador)."""

    ejecutivo_id: uuid.UUID


# ---------------------------------------------------------------------------
# Actividades
# ---------------------------------------------------------------------------
class ActividadCreate(BaseModel):
    """Registro de actividad (historial de seguimiento)."""

    tipo: TipoActividad
    descripcion: str | None = None
    resultado: str | None = None
    empresa_id: uuid.UUID | None = None
    lead_id: uuid.UUID | None = None


class ActividadOut(BaseModel):
    """Representación pública de una actividad."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    empresa_id: uuid.UUID | None = None
    lead_id: uuid.UUID | None = None
    usuario_id: uuid.UUID | None = None
    tipo: TipoActividad
    descripcion: str | None = None
    resultado: str | None = None
    created_at: datetime
