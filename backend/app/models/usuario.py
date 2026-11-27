"""Modelo de usuarios: administradores, ejecutivos de ventas y presidencia."""

import uuid

from sqlalchemy import CheckConstraint, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampsMixin
from app.models.enums import EstadoUsuario, RolUsuario

# Columnas que el propio ejecutivo puede editar en su perfil.
CAMPOS_PERFIL_PROPIO = (
    "nombre_completo",
    "telefono",
    "whatsapp",
    "correo_contacto",
    "cargo",
    "experiencia",
    "especialidad",
    "foto_url",
)


class Usuario(TimestampsMixin, Base):
    """Usuario del sistema (admin, ejecutivo o presidencia)."""

    __tablename__ = "usuarios"
    __table_args__ = (
        CheckConstraint(
            "rol IN ('admin', 'ejecutivo', 'presidencia')",
            name="ck_usuarios_rol",
        ),
        CheckConstraint(
            "estado IN ('activo', 'bloqueado', 'inactivo')",
            name="ck_usuarios_estado",
        ),
    )

    nombre_completo: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(
        String(255), unique=True, index=True, nullable=False
    )
    # Hash bcrypt de la contraseña. Nunca se expone en la API.
    contrasena_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    # Datos de contacto del ejecutivo (usados para notificaciones comerciales).
    telefono: Mapped[str | None] = mapped_column(String(40))
    whatsapp: Mapped[str | None] = mapped_column(String(40))
    correo_contacto: Mapped[str | None] = mapped_column(String(255))

    # Perfil profesional.
    cargo: Mapped[str | None] = mapped_column(String(120))
    experiencia: Mapped[str | None] = mapped_column(Text)
    especialidad: Mapped[str | None] = mapped_column(String(150))
    foto_url: Mapped[str | None] = mapped_column(String(500))

    rol: Mapped[str] = mapped_column(
        String(20), nullable=False, default=RolUsuario.EJECUTIVO.value
    )
    estado: Mapped[str] = mapped_column(
        String(20), nullable=False, default=EstadoUsuario.ACTIVO.value
    )

    # Administrador que creó la cuenta.
    creado_por: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("usuarios.id", ondelete="SET NULL")
    )

    # Relaciones inversas útiles.
    empresas_asignadas = relationship(
        "Empresa", foreign_keys="Empresa.ejecutivo_id", back_populates="ejecutivo"
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Usuario {self.email} ({self.rol})>"
