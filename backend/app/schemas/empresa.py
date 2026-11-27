"""Esquemas Pydantic de empresas, contactos e importación."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ---------------------------------------------------------------------------
# Contactos
# ---------------------------------------------------------------------------
class ContactoBase(BaseModel):
    """Campos comunes de un contacto."""

    nombre: str = Field(min_length=2, max_length=150)
    cargo: str | None = Field(default=None, max_length=120)
    email: EmailStr | None = None
    whatsapp: str | None = Field(default=None, max_length=40)
    telefono: str | None = Field(default=None, max_length=40)


class ContactoCreate(ContactoBase):
    """Alta de contacto dentro de una empresa."""


class ContactoUpdate(BaseModel):
    """Edición de contacto (todos los campos opcionales)."""

    nombre: str | None = Field(default=None, min_length=2, max_length=150)
    cargo: str | None = Field(default=None, max_length=120)
    email: EmailStr | None = None
    whatsapp: str | None = Field(default=None, max_length=40)
    telefono: str | None = Field(default=None, max_length=40)
    estado: str | None = Field(default=None, pattern="^(activo|inactivo)$")


class ContactoOut(BaseModel):
    """Representación pública de un contacto."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    empresa_id: uuid.UUID
    nombre: str
    cargo: str | None = None
    email: EmailStr | None = None
    whatsapp: str | None = None
    telefono: str | None = None
    estado: str
    created_at: datetime


# ---------------------------------------------------------------------------
# Empresas
# ---------------------------------------------------------------------------
class EmpresaBase(BaseModel):
    """Campos comunes de una empresa."""

    razon_social: str = Field(min_length=2, max_length=255)
    nombre_comercial: str | None = Field(default=None, max_length=255)
    rubro: str | None = Field(default=None, max_length=120)
    ciudad: str | None = Field(default=None, max_length=120)
    pais: str | None = Field(default=None, max_length=120)
    sitio_web: str | None = Field(default=None, max_length=300)
    linkedin: str | None = Field(default=None, max_length=300)
    facebook: str | None = Field(default=None, max_length=300)
    instagram: str | None = Field(default=None, max_length=300)
    tamano_empresa: str | None = Field(default=None, max_length=30)
    estado: str | None = Field(default=None, max_length=30)


class EmpresaCreate(EmpresaBase):
    """Alta de empresa.

    `ejecutivo_id` solo puede fijarlo el administrador; un ejecutivo
    queda asignado automáticamente como responsable.
    """

    origen: str | None = Field(default=None, max_length=30)
    ejecutivo_id: uuid.UUID | None = None


class EmpresaUpdate(BaseModel):
    """Edición de empresa (todos los campos opcionales)."""

    razon_social: str | None = Field(default=None, min_length=2, max_length=255)
    nombre_comercial: str | None = Field(default=None, max_length=255)
    rubro: str | None = Field(default=None, max_length=120)
    ciudad: str | None = Field(default=None, max_length=120)
    pais: str | None = Field(default=None, max_length=120)
    sitio_web: str | None = Field(default=None, max_length=300)
    linkedin: str | None = Field(default=None, max_length=300)
    facebook: str | None = Field(default=None, max_length=300)
    instagram: str | None = Field(default=None, max_length=300)
    tamano_empresa: str | None = Field(default=None, max_length=30)
    estado: str | None = Field(default=None, max_length=30)
    # Reasignación de ejecutivo (solo administrador).
    ejecutivo_id: uuid.UUID | None = None


class EmpresaOut(BaseModel):
    """Representación pública de una empresa."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    razon_social: str
    nombre_comercial: str | None = None
    rubro: str | None = None
    ciudad: str | None = None
    pais: str | None = None
    sitio_web: str | None = None
    linkedin: str | None = None
    facebook: str | None = None
    instagram: str | None = None
    tamano_empresa: str | None = None
    estado: str | None = None
    ejecutivo_id: uuid.UUID | None = None
    origen: str | None = None
    creado_por: uuid.UUID | None = None
    activo: bool = True
    created_at: datetime
    updated_at: datetime


class EmpresaDetalleOut(EmpresaOut):
    """Empresa con sus contactos."""

    contactos: list[ContactoOut] = []


# ---------------------------------------------------------------------------
# Importación de base de clientes
# ---------------------------------------------------------------------------
class FilaImportada(BaseModel):
    """Resultado del procesamiento de una fila del archivo importado."""

    fila: int
    razon_social: str | None = None
    resultado: str  # creada | duplicada | error
    detalle: str | None = None


class ImportacionResultado(BaseModel):
    """Resumen de una importación de base de clientes."""

    nombre_archivo: str
    total_filas: int
    empresas_creadas: int
    contactos_creados: int
    leads_creados: int
    filas: list[FilaImportada]
