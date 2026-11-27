"""Esquemas Pydantic de preguntas frecuentes (FAQ)."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class FaqCreate(BaseModel):
    """Alta de pregunta frecuente (admin)."""

    pregunta: str = Field(min_length=3, max_length=500)
    respuesta: str = Field(min_length=3, max_length=4000)
    palabras_clave: str | None = Field(
        default=None, max_length=500,
        description="Palabras que ayudan a emparejar la pregunta (separadas por comas)",
    )
    activo: bool = True


class FaqUpdate(BaseModel):
    """Edición de pregunta frecuente."""

    pregunta: str | None = Field(default=None, min_length=3, max_length=500)
    respuesta: str | None = Field(default=None, min_length=3, max_length=4000)
    palabras_clave: str | None = Field(default=None, max_length=500)
    activo: bool | None = None


class FaqOut(BaseModel):
    """Representación de una pregunta frecuente."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    pregunta: str
    palabras_clave: str | None = None
    respuesta: str
    activo: bool
    created_at: datetime
