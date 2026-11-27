"""Modelos de paquetes comerciales."""

from sqlalchemy import (
    CheckConstraint,
    Column,
    ForeignKey,
    JSON,
    Numeric,
    String,
    Table,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import CreatedAtMixin

# Tabla intermedia paquete <-> stand (muchos a muchos).
paquete_stand = Table(
    "paquete_stand",
    Base.metadata,
    Column(
        "paquete_id",
        Uuid(as_uuid=True),
        ForeignKey("paquetes.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "stand_id",
        Uuid(as_uuid=True),
        ForeignKey("stands.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class Paquete(CreatedAtMixin, Base):
    """Paquete comercial (Diamante, Platino, Oro, etc.)."""

    __tablename__ = "paquetes"
    __table_args__ = (
        CheckConstraint(
            "estado IN ('activo', 'inactivo')", name="ck_paquetes_estado"
        ),
    )

    nombre: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    descripcion: Mapped[str | None] = mapped_column(Text)
    precio: Mapped[object | None] = mapped_column(Numeric(12, 2))
    beneficios: Mapped[object | None] = mapped_column(JSON)  # Lista de beneficios
    condiciones: Mapped[str | None] = mapped_column(Text)
    estado: Mapped[str] = mapped_column(String(20), nullable=False, default="activo")

    stands = relationship(
        "Stand", secondary=paquete_stand, back_populates="paquetes"
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Paquete {self.nombre}>"
