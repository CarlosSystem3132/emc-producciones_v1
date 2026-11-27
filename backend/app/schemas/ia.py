"""Esquemas Pydantic del módulo de IA (chat, clasificación y redacción)."""

import uuid

from pydantic import BaseModel, Field


class ChatMensaje(BaseModel):
    """Mensaje del historial de conversación."""

    rol: str = Field(pattern="^(usuario|asistente)$")
    contenido: str = Field(min_length=1, max_length=2000)


class ChatRequest(BaseModel):
    """Consulta del chat público (asistente de atención)."""

    mensajes: list[ChatMensaje] = Field(min_length=1, max_length=20)


class ChatResponse(BaseModel):
    """Respuesta del asistente."""

    respuesta: str
    proveedor: str
    modelo: str


class ClasificarLeadRequest(BaseModel):
    """Clasificación asistida de un lead (requiere validación humana)."""

    lead_id: uuid.UUID
    notas: str = Field(min_length=5, max_length=4000)
    # Si es true, aplica el estado sugerido y registra la actividad.
    aplicar: bool = False


class ClasificacionSugerida(BaseModel):
    """Sugerencia de clasificación del lead."""

    estado_sugerido: str
    prioridad_sugerida: str
    proxima_accion: str
    justificacion: str
    aplicado: bool = False
    proveedor: str | None = None


class RedactarRequest(BaseModel):
    """Redacción asistida de una comunicación comercial."""

    empresa_id: uuid.UUID
    tipo: str = Field(
        default="invitacion",
        pattern="^(invitacion|seguimiento|nutricion|propuesta)$",
    )
    canal: str = Field(default="whatsapp", pattern="^(email|whatsapp)$")
    contexto_extra: str | None = Field(default=None, max_length=2000)


class RedactarResponse(BaseModel):
    """Texto redactado (requiere revisión humana antes de enviarse)."""

    contenido: str
    proveedor: str
    modelo: str


class ProveedorEstadoOut(BaseModel):
    """Estado de un proveedor de IA (nunca expone la API key)."""

    nombre: str
    modelo: str
    consultas_hoy: int
    limite_diario: int
    agotado_hoy: bool
    disponible: bool
