"""Esquemas Pydantic de reservas y notificaciones."""

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ---------------------------------------------------------------------------
# Reservas
# ---------------------------------------------------------------------------
class EmpresaReservaWeb(BaseModel):
    """Datos de la empresa en el formulario público de reserva."""

    razon_social: str = Field(min_length=2, max_length=255)
    nombre_comercial: str | None = Field(default=None, max_length=255)
    rubro: str | None = Field(default=None, max_length=120)
    ciudad: str | None = Field(default=None, max_length=120)
    pais: str | None = Field(default=None, max_length=120)


class ContactoReservaWeb(BaseModel):
    """Datos del contacto en el formulario público de reserva."""

    nombre: str = Field(min_length=2, max_length=150)
    cargo: str | None = Field(default=None, max_length=120)
    email: EmailStr | None = None
    whatsapp: str | None = Field(default=None, max_length=40)
    telefono: str | None = Field(default=None, max_length=40)


class ReservaWebCreate(BaseModel):
    """Solicitud pública de reserva temporal de un stand."""

    stand_codigo: str = Field(min_length=1, max_length=30)
    empresa: EmpresaReservaWeb
    contacto: ContactoReservaWeb


class ReservaOut(BaseModel):
    """Representación pública de una reserva."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    empresa_id: uuid.UUID
    lead_id: uuid.UUID | None = None
    stand_id: uuid.UUID
    ejecutivo_id: uuid.UUID | None = None
    estado: str
    fecha_inicio: datetime | None = None
    fecha_expiracion: datetime | None = None
    fecha_extension: datetime | None = None
    motivo_extension: str | None = None
    monto: Decimal | None = None
    comprobante_url: str | None = None
    contrato_url: str | None = None
    created_at: datetime


class ReservaWebOut(BaseModel):
    """Respuesta del formulario público de reserva."""

    reserva_id: uuid.UUID
    stand_codigo: str
    estado: str
    fecha_expiracion: datetime | None = None
    mensaje: str


class ReservaExtender(BaseModel):
    """Extensión única de una reserva (30 o 60 minutos)."""

    minutos: int = Field(description="30 o 60")
    motivo: str = Field(min_length=3, max_length=300)


class ReservaVender(BaseModel):
    """Confirmación de venta de un stand."""

    monto: Decimal = Field(gt=0)
    comprobante_url: str | None = Field(default=None, max_length=500)
    contrato_url: str | None = Field(default=None, max_length=500)


class ReservaCancelar(BaseModel):
    """Cancelación de una reserva."""

    motivo: str | None = Field(default=None, max_length=300)


# ---------------------------------------------------------------------------
# Notificaciones
# ---------------------------------------------------------------------------
class NotificacionOut(BaseModel):
    """Representación pública de una notificación."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    usuario_id: uuid.UUID
    tipo: str
    titulo: str
    mensaje: str
    canal: str
    estado: str
    referencia_id: uuid.UUID | None = None
    created_at: datetime
