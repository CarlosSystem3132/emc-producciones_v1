"""Modelo de notificaciones a usuarios."""

import uuid

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import CreatedAtMixin


class Notificacion(CreatedAtMixin, Base):
    """Notificación dirigida a un usuario (panel, email o WhatsApp)."""

    __tablename__ = "notificaciones"
    __table_args__ = (
        CheckConstraint(
            "canal IN ('panel', 'email', 'whatsapp')",
            name="ck_notificaciones_canal",
        ),
        CheckConstraint(
            "estado IN ('pendiente', 'enviado', 'leido')",
            name="ck_notificaciones_estado",
        ),
        Index("ix_notificaciones_usuario_id", "usuario_id"),
    )

    usuario_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="CASCADE"),
        nullable=False,
    )
    tipo: Mapped[str] = mapped_column(String(30), nullable=False)
    titulo: Mapped[str] = mapped_column(String(200), nullable=False)
    mensaje: Mapped[str] = mapped_column(Text, nullable=False)
    canal: Mapped[str] = mapped_column(String(20), nullable=False, default="panel")
    estado: Mapped[str] = mapped_column(String(20), nullable=False, default="pendiente")

    # Registro relacionado (reserva, lead, etc.). Sin FK: puede apuntar a
    # distintas tablas según el tipo de notificación.
    referencia_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True))

    usuario = relationship("Usuario", foreign_keys=[usuario_id])

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Notificacion {self.id} ({self.tipo})>"
