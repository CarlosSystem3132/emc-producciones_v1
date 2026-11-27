"""Esquemas Pydantic de comunicación comercial: plantillas, campañas y envíos."""

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ---------------------------------------------------------------------------
# Plantillas
# ---------------------------------------------------------------------------
class PlantillaCreate(BaseModel):
    """Alta de plantilla con variables `{{nombre}}`."""

    nombre: str = Field(min_length=2, max_length=150)
    tipo: str = Field(pattern="^(invitacion|propuesta|contrato|nutricion)$")
    canal: str = Field(pattern="^(email|whatsapp|pdf)$")
    contenido: str = Field(min_length=1)
    estado: str = Field(default="activa", pattern="^(activa|inactiva)$")


class PlantillaUpdate(BaseModel):
    """Edición de plantilla."""

    nombre: str | None = Field(default=None, min_length=2, max_length=150)
    tipo: str | None = Field(default=None, pattern="^(invitacion|propuesta|contrato|nutricion)$")
    canal: str | None = Field(default=None, pattern="^(email|whatsapp|pdf)$")
    contenido: str | None = None
    estado: str | None = Field(default=None, pattern="^(activa|inactiva)$")


class PlantillaOut(BaseModel):
    """Representación pública de una plantilla."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    nombre: str
    tipo: str
    canal: str
    contenido: str
    estado: str
    ambito: str = "global"
    creado_por: uuid.UUID | None = None
    created_at: datetime


class PlantillaPreview(BaseModel):
    """Vista previa de una plantilla renderizada."""

    plantilla_id: uuid.UUID
    # Contexto de ejemplo para sustituir las variables.
    empresa_id: uuid.UUID | None = None
    lead_id: uuid.UUID | None = None


class PlantillaRender(BaseModel):
    """Resultado del renderizado."""

    contenido: str
    variables_detectadas: list[str]


# ---------------------------------------------------------------------------
# Comunicaciones
# ---------------------------------------------------------------------------
class ComunicacionEnviar(BaseModel):
    """Envío de una comunicación a una empresa (revisión humana previa)."""

    plantilla_id: uuid.UUID
    empresa_id: uuid.UUID
    contacto_id: uuid.UUID | None = None
    lead_id: uuid.UUID | None = None
    canal: str = Field(pattern="^(email|whatsapp)$")
    # Permite personalizar el contenido renderizado antes de enviar.
    contenido_override: str | None = None


class ComunicacionOut(BaseModel):
    """Representación pública de una comunicación."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    empresa_id: uuid.UUID | None = None
    lead_id: uuid.UUID | None = None
    contacto_id: uuid.UUID | None = None
    canal: str
    plantilla_id: uuid.UUID | None = None
    contenido: str | None = None
    estado: str
    agente: str | None = None
    created_at: datetime


class ComunicacionCallback(BaseModel):
    """Actualización de estado desde n8n (webhook de seguimiento)."""

    comunicacion_id: uuid.UUID
    estado: str = Field(pattern="^(enviado|entregado|leido|respondido|error)$")
    detalle: str | None = None


# ---------------------------------------------------------------------------
# Propuestas PDF
# ---------------------------------------------------------------------------
class PropuestaRequest(BaseModel):
    """Generación de propuesta comercial personalizada (PDF)."""

    lead_id: uuid.UUID | None = None
    empresa_id: uuid.UUID
    stand_id: uuid.UUID | None = None
    paquete_id: uuid.UUID | None = None
    precio_ofrecido: Decimal | None = Field(default=None, ge=0)
    condiciones: str | None = None
    vigencia_dias: int = Field(default=15, ge=1, le=90)


class DocumentoOut(BaseModel):
    """Representación pública de un documento generado."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    empresa_id: uuid.UUID | None = None
    lead_id: uuid.UUID | None = None
    tipo: str
    nombre: str
    url: str
    created_at: datetime


# ---------------------------------------------------------------------------
# Campañas
# ---------------------------------------------------------------------------
class CampanaCreate(BaseModel):
    """Alta de campaña de difusión.

    `segmento` acepta: `todos`, `leads:<estado>`, `empresas:<rubro>`.
    """

    nombre: str = Field(min_length=2, max_length=150)
    segmento: str = Field(min_length=2, max_length=150)
    plantilla_id: uuid.UUID
    canal: str = Field(pattern="^(email|whatsapp)$")
    limite_diario: int | None = Field(default=None, ge=1, le=1000)
    fecha_inicio: datetime | None = None
    fecha_fin: datetime | None = None


class CampanaUpdate(BaseModel):
    """Edición de campaña (solo en estado borrador)."""

    nombre: str | None = Field(default=None, min_length=2, max_length=150)
    segmento: str | None = Field(default=None, min_length=2, max_length=150)
    plantilla_id: uuid.UUID | None = None
    canal: str | None = Field(default=None, pattern="^(email|whatsapp)$")
    limite_diario: int | None = Field(default=None, ge=1, le=1000)
    fecha_inicio: datetime | None = None
    fecha_fin: datetime | None = None


class CampanaOut(BaseModel):
    """Representación pública de una campaña."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    nombre: str
    segmento: str | None = None
    plantilla_id: uuid.UUID | None = None
    canal: str
    estado: str
    fecha_inicio: datetime | None = None
    fecha_fin: datetime | None = None
    limite_diario: int | None = None
    creado_por: uuid.UUID | None = None
    created_at: datetime


class CampanaEnvioResultado(BaseModel):
    """Resultado del envío de una campaña."""

    campana_id: uuid.UUID
    destinatarios: int
    enviados: int
    omitidos_frecuencia: int
    errores: int
    detalle: str
