"""Modelo de reservas de stands (bloqueo temporal, reserva y venta)."""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Numeric, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import CreatedAtMixin


class Reserva(CreatedAtMixin, Base):
    """Reserva de un stand por una empresa.

    Flujo: bloqueado (30 min) -> reservado -> vendido | expirado | cancelado.
    Ver `docs/06-reglas-de-reserva.md`.
    """

    __tablename__ = "reservas"
    __table_args__ = (
        CheckConstraint(
            "estado IN ('bloqueado', 'reservado', 'vendido', 'expirado',"
            " 'cancelado')",
            name="ck_reservas_estado",
        ),
        Index("ix_reservas_stand_id", "stand_id"),
        Index("ix_reservas_empresa_id", "empresa_id"),
        Index("ix_reservas_ejecutivo_id", "ejecutivo_id"),
        Index("ix_reservas_estado", "estado"),
    )

    empresa_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("empresas.id", ondelete="RESTRICT"),
        nullable=False,
    )
    lead_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("leads.id", ondelete="SET NULL")
    )
    stand_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("stands.id", ondelete="RESTRICT"),
        nullable=False,
    )
    ejecutivo_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("usuarios.id", ondelete="SET NULL")
    )

    estado: Mapped[str] = mapped_column(String(20), nullable=False)

    # Control del bloqueo temporal (30 minutos) y su extensión única.
    fecha_inicio: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    fecha_expiracion: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    fecha_extension: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    motivo_extension: Mapped[str | None] = mapped_column(String(300))

    # Datos de la venta.
    monto: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    comprobante_url: Mapped[str | None] = mapped_column(String(500))
    contrato_url: Mapped[str | None] = mapped_column(String(500))

    empresa = relationship("Empresa")
    lead = relationship("Lead")
    stand = relationship("Stand", foreign_keys=[stand_id])
    ejecutivo = relationship("Usuario", foreign_keys=[ejecutivo_id])

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Reserva {self.id} ({self.estado})>"
