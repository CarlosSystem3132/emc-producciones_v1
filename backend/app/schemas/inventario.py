"""Esquemas Pydantic de inventario: zonas, stands y paquetes."""

import uuid
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------------------
# Zonas
# ---------------------------------------------------------------------------
class ZonaCreate(BaseModel):
    """Alta de zona del recinto."""

    nombre: str = Field(min_length=2, max_length=120)
    tipo: str = Field(pattern="^(interior|exterior)$")
    descripcion: str | None = None
    capacidad: int | None = Field(default=None, ge=0)


class ZonaUpdate(BaseModel):
    """Edición de zona."""

    nombre: str | None = Field(default=None, min_length=2, max_length=120)
    tipo: str | None = Field(default=None, pattern="^(interior|exterior)$")
    descripcion: str | None = None
    capacidad: int | None = Field(default=None, ge=0)


class ZonaOut(BaseModel):
    """Representación pública de una zona."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    nombre: str
    tipo: str
    descripcion: str | None = None
    capacidad: int | None = None


# ---------------------------------------------------------------------------
# Stands
# ---------------------------------------------------------------------------
class StandCreate(BaseModel):
    """Alta de stand, cancha o espacio exterior."""

    codigo: str = Field(min_length=1, max_length=30)
    zona_id: uuid.UUID
    tipo: str = Field(default="stand", pattern="^(stand|cancha|espacio_exterior)$")
    dimensiones: str | None = Field(default=None, max_length=120)
    precio_base: Decimal | None = Field(default=None, ge=0)
    descripcion: str | None = None
    estado: str = Field(
        default="disponible",
        pattern="^(disponible|bloqueado_temporal|reservado|vendido|no_disponible)$",
    )
    ejecutivo_id: uuid.UUID | None = None


class StandUpdate(BaseModel):
    """Edición de stand. El estado lo gestiona el motor de reservas."""

    codigo: str | None = Field(default=None, min_length=1, max_length=30)
    zona_id: uuid.UUID | None = None
    tipo: str | None = Field(
        default=None, pattern="^(stand|cancha|espacio_exterior)$"
    )
    dimensiones: str | None = Field(default=None, max_length=120)
    precio_base: Decimal | None = Field(default=None, ge=0)
    descripcion: str | None = None
    estado: str | None = Field(
        default=None,
        pattern="^(disponible|bloqueado_temporal|reservado|vendido|no_disponible)$",
    )
    ejecutivo_id: uuid.UUID | None = None


class StandOut(BaseModel):
    """Representación pública de un stand."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    codigo: str
    zona_id: uuid.UUID
    tipo: str
    dimensiones: str | None = None
    precio_base: Decimal | None = None
    descripcion: str | None = None
    estado: str
    ejecutivo_id: uuid.UUID | None = None
    reserva_activa_id: uuid.UUID | None = None


class StandPublicoOut(BaseModel):
    """Stand visible en el plano público (sin datos internos)."""

    model_config = ConfigDict(from_attributes=True)

    codigo: str
    zona: str
    tipo: str
    dimensiones: str | None = None
    precio_base: Decimal | None = None
    descripcion: str | None = None
    estado: str


# ---------------------------------------------------------------------------
# Paquetes
# ---------------------------------------------------------------------------
class PaqueteCreate(BaseModel):
    """Alta de paquete comercial."""

    nombre: str = Field(min_length=2, max_length=120)
    descripcion: str | None = None
    precio: Decimal | None = Field(default=None, ge=0)
    beneficios: list[str] | None = None
    condiciones: str | None = None
    estado: str = Field(default="activo", pattern="^(activo|inactivo)$")


class PaqueteUpdate(BaseModel):
    """Edición de paquete."""

    nombre: str | None = Field(default=None, min_length=2, max_length=120)
    descripcion: str | None = None
    precio: Decimal | None = Field(default=None, ge=0)
    beneficios: list[str] | None = None
    condiciones: str | None = None
    estado: str | None = Field(default=None, pattern="^(activo|inactivo)$")


class PaqueteOut(BaseModel):
    """Representación pública de un paquete."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    nombre: str
    descripcion: str | None = None
    precio: Decimal | None = None
    beneficios: list[str] | None = None
    condiciones: str | None = None
    estado: str


class PaqueteStands(BaseModel):
    """Asociación de stands a un paquete (reemplaza la lista actual)."""

    stand_ids: list[uuid.UUID]
