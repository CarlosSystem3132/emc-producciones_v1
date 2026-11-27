"""Esquemas Pydantic de agentes de IA, estrategias, configuraciones,
aprobaciones de envío y prospección."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------------------
# Agentes de IA
# ---------------------------------------------------------------------------
class AgenteUpdate(BaseModel):
    """Edición de un agente por el administrador."""

    nombre: str | None = Field(default=None, min_length=2, max_length=120)
    descripcion: str | None = None
    objetivo: str | None = None
    meta: str | None = None
    reglas: str | None = None
    prompt_sistema: str | None = None
    modo: str | None = Field(default=None, pattern="^(automatico|confirmacion)$")
    activo: bool | None = None


class AgenteOut(BaseModel):
    """Representación de un agente de IA."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    clave: str
    nombre: str
    descripcion: str | None = None
    objetivo: str | None = None
    meta: str | None = None
    reglas: str | None = None
    prompt_sistema: str | None = None
    modo: str
    activo: bool
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Estrategias
# ---------------------------------------------------------------------------
class EstrategiaGenerar(BaseModel):
    """Solicitud de generación de propuesta estratégica (Agente 1).

    Si no se indican objetivo/meta/reglas, se usan los del agente
    configurados por el administrador.
    """

    objetivo: str | None = Field(default=None, max_length=4000)
    meta: str | None = Field(default=None, max_length=4000)
    reglas: str | None = Field(default=None, max_length=4000)


class EstrategiaResolver(BaseModel):
    """Aprobación o rechazo de una estrategia (decisión humana)."""

    notas_admin: str | None = Field(default=None, max_length=2000)


class EstrategiaOut(BaseModel):
    """Representación de una estrategia."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    agente_id: uuid.UUID | None = None
    objetivo: str
    meta: str | None = None
    reglas: str | None = None
    propuesta: str
    estado: str
    aprobado_por: uuid.UUID | None = None
    notas_admin: str | None = None
    fecha_aprobacion: datetime | None = None
    created_at: datetime


# ---------------------------------------------------------------------------
# Configuraciones (modos por acción)
# ---------------------------------------------------------------------------
class ConfiguracionOut(BaseModel):
    """Configuración clave/valor."""

    model_config = ConfigDict(from_attributes=True)

    clave: str
    valor: str
    descripcion: str | None = None


class ConfiguracionUpdate(BaseModel):
    """Cambio del valor de una configuración."""

    valor: str = Field(min_length=1, max_length=255)


# ---------------------------------------------------------------------------
# Aprobaciones de envío (cola del ejecutivo)
# ---------------------------------------------------------------------------
class AprobacionOut(BaseModel):
    """Envío pendiente de confirmación."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    empresa_id: uuid.UUID
    lead_id: uuid.UUID | None = None
    plantilla_id: uuid.UUID | None = None
    tipo: str
    canal: str
    contenido: str
    estado: str
    ejecutivo_id: uuid.UUID | None = None
    fecha_resolucion: datetime | None = None
    created_at: datetime


# ---------------------------------------------------------------------------
# Prospección (Agente 2)
# ---------------------------------------------------------------------------
class ProspeccionRequest(BaseModel):
    """Ejecución de prospección de empresas."""

    consulta: str = Field(
        min_length=3, max_length=300,
        description="Ej: 'fábricas de cerámica en Bolivia'",
    )
    cantidad: int = Field(default=10, ge=1, le=50)


class EmpresaProspeccion(BaseModel):
    """Empresa encontrada por la prospección."""

    nombre: str
    correo: str | None = None
    whatsapp: str | None = None
    telefono: str | None = None
    rubro: str | None = None
    ciudad: str | None = None
    pais: str | None = None
    sitio_web: str | None = None
    redes: str | None = None
    origen: str = "prospeccion"


class ProspeccionResultado(BaseModel):
    """Resultado de una ejecución de prospección."""

    modo: str  # "busqueda" | "asistido"
    mensaje: str
    plan_busqueda: list[str] = []
    empresas_encontradas: int = 0
    empresas_creadas: int = 0
    duplicadas: int = 0
    errores: int = 0
    asignacion: list[dict] = []


# ---------------------------------------------------------------------------
# Envíos del Agente 3
# ---------------------------------------------------------------------------
class EnviosOrganizarRequest(BaseModel):
    """Organización de envíos para una o varias empresas."""

    empresa_id: uuid.UUID | None = None
    canal: str = Field(default="email", pattern="^(email|whatsapp)$")


class EnviosOrganizarResultado(BaseModel):
    """Resultado de la organización de envíos."""

    procesadas: int
    enviados: int
    pendientes_aprobacion: int
    omitidas: int
    detalle: str
