"""Modelos de zonas y stands del recinto ferial."""

import uuid
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import CreatedAtMixin, TimestampsMixin


class Zona(CreatedAtMixin, Base):
    """Zona del recinto (interior o exterior)."""

    __tablename__ = "zonas"
    __table_args__ = (
        CheckConstraint("tipo IN ('interior', 'exterior')", name="ck_zonas_tipo"),
    )

    nombre: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    tipo: Mapped[str] = mapped_column(String(20), nullable=False)
    descripcion: Mapped[str | None] = mapped_column(Text)
    capacidad: Mapped[int | None] = mapped_column()

    stands = relationship("Stand", back_populates="zona")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Zona {self.nombre}>"


class Stand(TimestampsMixin, Base):
    """Stand, cancha o espacio exterior disponible para la venta."""

    __tablename__ = "stands"
    __table_args__ = (
        CheckConstraint(
            "tipo IN ('stand', 'cancha', 'espacio_exterior')",
            name="ck_stands_tipo",
        ),
        CheckConstraint(
            "estado IN ('disponible', 'bloqueado_temporal', 'reservado',"
            " 'vendido', 'no_disponible')",
            name="ck_stands_estado",
        ),
        Index("ix_stands_zona_id", "zona_id"),
        Index("ix_stands_estado", "estado"),
    )

    codigo: Mapped[str] = mapped_column(
        String(30), unique=True, nullable=False, index=True
    )
    zona_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("zonas.id", ondelete="RESTRICT"), nullable=False
    )
    tipo: Mapped[str] = mapped_column(String(30), nullable=False, default="stand")
    dimensiones: Mapped[str | None] = mapped_column(String(120))
    precio_base: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    descripcion: Mapped[str | None] = mapped_column(Text)

    estado: Mapped[str] = mapped_column(
        String(30), nullable=False, default="disponible"
    )

    # Ejecutivo responsable del stand.
    ejecutivo_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("usuarios.id", ondelete="SET NULL")
    )

    # Puntero denormalizado a la reserva activa (sin FK para evitar
    # dependencia circular con la tabla reservas). La integridad se
    # garantiza en la lógica de negocio (servicio de reservas).
    reserva_activa_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )

    zona = relationship("Zona", back_populates="stands")
    paquetes = relationship(
        "Paquete", secondary="paquete_stand", back_populates="stands"
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Stand {self.codigo} ({self.estado})>"
