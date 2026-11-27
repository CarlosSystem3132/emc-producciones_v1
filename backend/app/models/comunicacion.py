"""Modelos de comunicación comercial: plantillas, campañas y comunicaciones."""

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import CreatedAtMixin


class Plantilla(CreatedAtMixin, Base):
    """Plantilla de comunicación con variables.

    `ambito`: `global` (creada por el administrador, usable por todos)
    o `personal` (creada por un ejecutivo para su propio uso).
    """

    __tablename__ = "plantillas"
    __table_args__ = (
        CheckConstraint(
            "tipo IN ('invitacion', 'propuesta', 'contrato', 'nutricion')",
            name="ck_plantillas_tipo",
        ),
        CheckConstraint(
            "canal IN ('email', 'whatsapp', 'pdf')", name="ck_plantillas_canal"
        ),
        CheckConstraint(
            "estado IN ('activa', 'inactiva')", name="ck_plantillas_estado"
        ),
    )

    nombre: Mapped[str] = mapped_column(String(150), nullable=False)
    tipo: Mapped[str] = mapped_column(String(30), nullable=False)
    canal: Mapped[str] = mapped_column(String(20), nullable=False)
    contenido: Mapped[str] = mapped_column(Text, nullable=False)
    estado: Mapped[str] = mapped_column(String(20), nullable=False, default="activa")
    ambito: Mapped[str] = mapped_column(String(20), nullable=False, default="global")
    creado_por: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("usuarios.id", ondelete="SET NULL")
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Plantilla {self.nombre}>"


class Campana(CreatedAtMixin, Base):
    """Campaña de difusión comercial (email o WhatsApp)."""

    __tablename__ = "campanas"
    __table_args__ = (
        CheckConstraint(
            "canal IN ('email', 'whatsapp')", name="ck_campanas_canal"
        ),
        CheckConstraint(
            "estado IN ('borrador', 'aprobada', 'enviando', 'finalizada')",
            name="ck_campanas_estado",
        ),
    )

    nombre: Mapped[str] = mapped_column(String(150), nullable=False)
    segmento: Mapped[str | None] = mapped_column(String(150))
    plantilla_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("plantillas.id", ondelete="SET NULL")
    )
    canal: Mapped[str] = mapped_column(String(20), nullable=False)
    estado: Mapped[str] = mapped_column(String(20), nullable=False, default="borrador")
    fecha_inicio: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    fecha_fin: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    limite_diario: Mapped[int | None] = mapped_column(Integer)

    creado_por: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("usuarios.id", ondelete="SET NULL")
    )

    plantilla = relationship("Plantilla")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Campana {self.nombre} ({self.estado})>"


class Comunicacion(CreatedAtMixin, Base):
    """Registro de una comunicación enviada a una empresa."""

    __tablename__ = "comunicaciones"
    __table_args__ = (
        CheckConstraint(
            "canal IN ('email', 'whatsapp', 'chat')",
            name="ck_comunicaciones_canal",
        ),
        CheckConstraint(
            "estado IN ('enviado', 'entregado', 'leido', 'respondido', 'error')",
            name="ck_comunicaciones_estado",
        ),
        Index("ix_comunicaciones_empresa_id", "empresa_id"),
        Index("ix_comunicaciones_lead_id", "lead_id"),
    )

    empresa_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("empresas.id", ondelete="CASCADE")
    )
    lead_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("leads.id", ondelete="SET NULL")
    )
    contacto_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("contactos.id", ondelete="SET NULL")
    )

    canal: Mapped[str] = mapped_column(String(20), nullable=False)
    plantilla_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("plantillas.id", ondelete="SET NULL")
    )
    campana_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("campanas.id", ondelete="SET NULL"),
        index=True,
    )
    contenido: Mapped[str | None] = mapped_column(Text)
    estado: Mapped[str] = mapped_column(String(20), nullable=False)

    # Quién envió: usuario o agente de IA.
    agente: Mapped[str | None] = mapped_column(String(60))

    empresa = relationship("Empresa")
    lead = relationship("Lead")
    contacto = relationship("Contacto")
    plantilla = relationship("Plantilla")
    campana = relationship("Campana")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Comunicacion {self.id} ({self.canal})>"
