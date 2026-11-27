"""Modelos de empresas y contactos."""

import uuid

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Index, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import CreatedAtMixin, TimestampsMixin


class Empresa(TimestampsMixin, Base):
    """Empresa expositora o prospecto comercial."""

    __tablename__ = "empresas"
    __table_args__ = (
        Index("ix_empresas_ejecutivo_id", "ejecutivo_id"),
        Index("ix_empresas_razon_social", "razon_social"),
    )

    razon_social: Mapped[str] = mapped_column(String(255), nullable=False)
    nombre_comercial: Mapped[str | None] = mapped_column(String(255))
    rubro: Mapped[str | None] = mapped_column(String(120), index=True)
    ciudad: Mapped[str | None] = mapped_column(String(120))
    pais: Mapped[str | None] = mapped_column(String(120))
    sitio_web: Mapped[str | None] = mapped_column(String(300))
    linkedin: Mapped[str | None] = mapped_column(String(300))
    facebook: Mapped[str | None] = mapped_column(String(300))
    instagram: Mapped[str | None] = mapped_column(String(300))
    tamano_empresa: Mapped[str | None] = mapped_column(String(30))
    estado: Mapped[str | None] = mapped_column(String(30))

    # Ejecutivo asignado (cada ejecutivo solo ve las suyas).
    ejecutivo_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Origen del registro: web, chat, whatsapp, importacion, prospeccion.
    origen: Mapped[str | None] = mapped_column(String(30))

    # Soft delete: los registros se desactivan en lugar de borrarse.
    activo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, index=True
    )

    # Usuario que registró la empresa.
    creado_por: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("usuarios.id", ondelete="SET NULL")
    )

    ejecutivo = relationship(
        "Usuario", foreign_keys=[ejecutivo_id], back_populates="empresas_asignadas"
    )
    contactos = relationship(
        "Contacto", back_populates="empresa", cascade="all, delete-orphan"
    )
    leads = relationship("Lead", back_populates="empresa")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Empresa {self.razon_social}>"


class Contacto(CreatedAtMixin, Base):
    """Persona de contacto de una empresa."""

    __tablename__ = "contactos"
    __table_args__ = (
        CheckConstraint(
            "estado IN ('activo', 'inactivo')", name="ck_contactos_estado"
        ),
        Index("ix_contactos_empresa_id", "empresa_id"),
    )

    empresa_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
    )
    nombre: Mapped[str] = mapped_column(String(150), nullable=False)
    cargo: Mapped[str | None] = mapped_column(String(120))
    email: Mapped[str | None] = mapped_column(String(255))
    whatsapp: Mapped[str | None] = mapped_column(String(40))
    telefono: Mapped[str | None] = mapped_column(String(40))
    estado: Mapped[str] = mapped_column(
        String(20), nullable=False, default="activo"
    )

    empresa = relationship("Empresa", back_populates="contactos")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Contacto {self.nombre}>"
