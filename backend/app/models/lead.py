"""Modelo de leads y oportunidades comerciales."""

import uuid

from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import CreatedAtMixin


class Lead(CreatedAtMixin, Base):
    """Lead / oportunidad comercial asociada a una empresa."""

    __tablename__ = "leads"
    __table_args__ = (
        CheckConstraint(
            "estado IN ('prospecto', 'contactado', 'interesado',"
            " 'propuesta_enviada', 'en_negociacion', 'reserva_temporal',"
            " 'reservado', 'vendido', 'descartado')",
            name="ck_leads_estado",
        ),
        CheckConstraint(
            "prioridad IN ('alta', 'media', 'baja')", name="ck_leads_prioridad"
        ),
        Index("ix_leads_ejecutivo_id", "ejecutivo_id"),
        Index("ix_leads_empresa_id", "empresa_id"),
        Index("ix_leads_estado", "estado"),
    )

    empresa_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
    )
    contacto_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("contactos.id", ondelete="SET NULL")
    )
    ejecutivo_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("usuarios.id", ondelete="SET NULL")
    )

    origen: Mapped[str | None] = mapped_column(String(30))
    rubro: Mapped[str | None] = mapped_column(String(120))
    interes: Mapped[str | None] = mapped_column(String(30))
    prioridad: Mapped[str | None] = mapped_column(String(10))

    paquete_interes_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("paquetes.id", ondelete="SET NULL")
    )
    stand_interes_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("stands.id", ondelete="SET NULL")
    )

    estado: Mapped[str] = mapped_column(
        String(30), nullable=False, default="prospecto"
    )

    # Soft delete: los leads se desactivan en lugar de borrarse.
    activo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, index=True
    )
    proxima_accion: Mapped[str | None] = mapped_column(Text)
    fecha_proxima_accion: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )

    empresa = relationship("Empresa", back_populates="leads")
    contacto = relationship("Contacto")
    ejecutivo = relationship("Usuario", foreign_keys=[ejecutivo_id])

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Lead {self.id} ({self.estado})>"
