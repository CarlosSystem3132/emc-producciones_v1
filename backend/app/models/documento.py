"""Modelo de documentos comerciales (propuestas, contratos, comprobantes)."""

import uuid

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import CreatedAtMixin


class Documento(CreatedAtMixin, Base):
    """Documento asociado a una empresa o lead."""

    __tablename__ = "documentos"
    __table_args__ = (
        CheckConstraint(
            "tipo IN ('propuesta', 'contrato', 'comprobante')",
            name="ck_documentos_tipo",
        ),
        Index("ix_documentos_empresa_id", "empresa_id"),
        Index("ix_documentos_lead_id", "lead_id"),
    )

    empresa_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("empresas.id", ondelete="CASCADE")
    )
    lead_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("leads.id", ondelete="SET NULL")
    )

    tipo: Mapped[str] = mapped_column(String(20), nullable=False)
    nombre: Mapped[str] = mapped_column(String(255), nullable=False)
    url: Mapped[str] = mapped_column(String(500), nullable=False)

    empresa = relationship("Empresa")
    lead = relationship("Lead")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Documento {self.nombre}>"
