"""Esquemas Pydantic de usuarios, perfil y autenticación."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.enums import EstadoUsuario, RolUsuario


# ---------------------------------------------------------------------------
# Entrada
# ---------------------------------------------------------------------------
class UsuarioBase(BaseModel):
    """Campos comunes del perfil de usuario."""

    nombre_completo: str = Field(min_length=2, max_length=150)
    email: EmailStr
    telefono: str | None = Field(default=None, max_length=40)
    whatsapp: str | None = Field(default=None, max_length=40)
    correo_contacto: EmailStr | None = Field(default=None, max_length=255)
    cargo: str | None = Field(default=None, max_length=120)
    experiencia: str | None = None
    especialidad: str | None = Field(default=None, max_length=150)
    foto_url: str | None = Field(default=None, max_length=500)


class UsuarioCreate(UsuarioBase):
    """Creación de usuario (solo administrador)."""

    contrasena: str = Field(min_length=8, max_length=128)
    rol: RolUsuario = RolUsuario.EJECUTIVO


class UsuarioUpdate(BaseModel):
    """Edición de usuario por parte del administrador.

    Todos los campos son opcionales. Solo el administrador puede
    cambiar `rol` y `estado`.
    """

    nombre_completo: str | None = Field(default=None, min_length=2, max_length=150)
    email: EmailStr | None = None
    telefono: str | None = Field(default=None, max_length=40)
    whatsapp: str | None = Field(default=None, max_length=40)
    correo_contacto: EmailStr | None = Field(default=None, max_length=255)
    cargo: str | None = Field(default=None, max_length=120)
    experiencia: str | None = None
    especialidad: str | None = Field(default=None, max_length=150)
    foto_url: str | None = Field(default=None, max_length=500)
    rol: RolUsuario | None = None
    estado: EstadoUsuario | None = None


class PerfilUpdate(BaseModel):
    """Edición del propio perfil (ejecutivo).

    No incluye `rol` ni `estado`: el ejecutivo no puede cambiarlos.
    """

    nombre_completo: str | None = Field(default=None, min_length=2, max_length=150)
    telefono: str | None = Field(default=None, max_length=40)
    whatsapp: str | None = Field(default=None, max_length=40)
    correo_contacto: EmailStr | None = Field(default=None, max_length=255)
    cargo: str | None = Field(default=None, max_length=120)
    experiencia: str | None = None
    especialidad: str | None = Field(default=None, max_length=150)
    foto_url: str | None = Field(default=None, max_length=500)
    contrasena: str | None = Field(default=None, min_length=8, max_length=128)


class ContrasenaReset(BaseModel):
    """Restablecimiento de contraseña por parte del administrador."""

    contrasena: str = Field(min_length=8, max_length=128)


class ContrasenaCambio(BaseModel):
    """Cambio de contraseña del propio usuario."""

    contrasena_actual: str = Field(min_length=1, max_length=128)
    contrasena_nueva: str = Field(min_length=8, max_length=128)


# ---------------------------------------------------------------------------
# Salida
# ---------------------------------------------------------------------------
class UsuarioOut(BaseModel):
    """Representación pública de un usuario (nunca incluye el hash)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    nombre_completo: str
    email: EmailStr
    telefono: str | None = None
    whatsapp: str | None = None
    correo_contacto: EmailStr | None = None
    cargo: str | None = None
    experiencia: str | None = None
    especialidad: str | None = None
    foto_url: str | None = None
    rol: RolUsuario
    estado: EstadoUsuario
    creado_por: uuid.UUID | None = None
    created_at: datetime
    updated_at: datetime


class TokenResponse(BaseModel):
    """Respuesta del inicio de sesión."""

    access_token: str
    token_type: str = "bearer"
