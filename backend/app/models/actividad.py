"""Modelo de actividades del CRM (historial de seguimiento)."""

import uuid

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import CreatedAtMixin


class Actividad(CreatedAtMixin, Base):
    """Actividad registrada sobre un lead o empresa."""

    __tablename__ = "actividades"
    __table_args__ = (
        CheckConstraint(
            "tipo IN ('llamada', 'nota', 'correo', 'whatsapp', 'reunion',"
            " 'cambio_estado')",
            name="ck_actividades_tipo",
        ),
        Index("ix_actividades_empresa_id", "empresa_id"),
        Index("ix_actividades_lead_id", "lead_id"),
        Index("ix_actividades_usuario_id", "usuario_id"),
    )

    empresa_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("empresas.id", ondelete="CASCADE")
    )
    lead_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("leads.id", ondelete="CASCADE")
    )
    usuario_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("usuarios.id", ondelete="SET NULL")
    )

    tipo: Mapped[str] = mapped_column(String(20), nullable=False)
    descripcion: Mapped[str | None] = mapped_column(Text)
    resultado: Mapped[str | None] = mapped_column(Text)

    empresa = relationship("Empresa")
    lead = relationship("Lead")
    usuario = relationship("Usuario", foreign_keys=[usuario_id])

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Actividad {self.id} ({self.tipo})>"
