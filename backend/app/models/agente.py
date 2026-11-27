"""Modelos de agentes de IA, estrategias, configuraciones y aprobaciones."""

import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import CreatedAtMixin, TimestampsMixin


class AgenteIA(TimestampsMixin, Base):
    """Agente de IA configurable por el administrador.

    `modo` define si el agente actúa automáticamente o requiere
    confirmación humana para sus acciones críticas.
    """

    __tablename__ = "agentes_ia"
    __table_args__ = (
        CheckConstraint(
            "modo IN ('automatico', 'confirmacion')", name="ck_agentes_ia_modo"
        ),
    )

    clave: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    nombre: Mapped[str] = mapped_column(String(120), nullable=False)
    descripcion: Mapped[str | None] = mapped_column(Text)

    # Configuración editable desde el panel del admin.
    objetivo: Mapped[str | None] = mapped_column(Text)
    meta: Mapped[str | None] = mapped_column(Text)
    reglas: Mapped[str | None] = mapped_column(Text)
    prompt_sistema: Mapped[str | None] = mapped_column(Text)

    modo: Mapped[str] = mapped_column(
        String(20), nullable=False, default="confirmacion"
    )
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    estrategias = relationship("Estrategia", back_populates="agente")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<AgenteIA {self.clave} ({self.modo})>"


class Estrategia(CreatedAtMixin, Base):
    """Propuesta estratégica generada por el Agente 1.

    Flujo: propuesta -> (aprobada | rechazada) por el administrador.
    La estrategia aprobada es la que coordinan los demás agentes.
    """

    __tablename__ = "estrategias"
    __table_args__ = (
        CheckConstraint(
            "estado IN ('propuesta', 'aprobada', 'rechazada')",
            name="ck_estrategias_estado",
        ),
        Index("ix_estrategias_estado", "estado"),
    )

    agente_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("agentes_ia.id", ondelete="SET NULL")
    )
    objetivo: Mapped[str] = mapped_column(Text, nullable=False)
    meta: Mapped[str | None] = mapped_column(Text)
    reglas: Mapped[str | None] = mapped_column(Text)
    propuesta: Mapped[str] = mapped_column(Text, nullable=False)

    estado: Mapped[str] = mapped_column(String(20), nullable=False, default="propuesta")
    aprobado_por: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("usuarios.id", ondelete="SET NULL")
    )
    notas_admin: Mapped[str | None] = mapped_column(Text)
    fecha_aprobacion: Mapped[object | None] = mapped_column(DateTime(timezone=True))

    agente = relationship("AgenteIA", back_populates="estrategias")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Estrategia {self.id} ({self.estado})>"


class Configuracion(CreatedAtMixin, Base):
    """Configuración clave/valor del sistema (modos por acción)."""

    __tablename__ = "configuraciones"
    __table_args__ = ()

    clave: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    valor: Mapped[str] = mapped_column(String(255), nullable=False)
    descripcion: Mapped[str | None] = mapped_column(Text)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Configuracion {self.clave}={self.valor}>"


class AprobacionEnvio(CreatedAtMixin, Base):
    """Cola de confirmación de envíos para el ejecutivo.

    Cuando una acción está configurada en modo `confirmacion`, el mensaje
    queda aquí en `pendiente` hasta que el ejecutivo lo apruebe (se envía)
    o lo rechace.
    """

    __tablename__ = "aprobaciones_envio"
    __table_args__ = (
        CheckConstraint(
            "canal IN ('email', 'whatsapp')", name="ck_aprobaciones_envio_canal"
        ),
        CheckConstraint(
            "estado IN ('pendiente', 'aprobado', 'rechazado')",
            name="ck_aprobaciones_envio_estado",
        ),
        Index("ix_aprobaciones_envio_ejecutivo_id", "ejecutivo_id"),
        Index("ix_aprobaciones_envio_estado", "estado"),
    )

    empresa_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
    )
    lead_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("leads.id", ondelete="SET NULL")
    )
    plantilla_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("plantillas.id", ondelete="SET NULL")
    )
    tipo: Mapped[str] = mapped_column(String(30), nullable=False)
    canal: Mapped[str] = mapped_column(String(20), nullable=False)
    contenido: Mapped[str] = mapped_column(Text, nullable=False)
    estado: Mapped[str] = mapped_column(String(20), nullable=False, default="pendiente")

    ejecutivo_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("usuarios.id", ondelete="SET NULL")
    )
    creado_por: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("usuarios.id", ondelete="SET NULL")
    )
    resuelto_por: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("usuarios.id", ondelete="SET NULL")
    )
    fecha_resolucion: Mapped[object | None] = mapped_column(DateTime(timezone=True))

    empresa = relationship("Empresa")
    ejecutivo = relationship("Usuario", foreign_keys=[ejecutivo_id])

    def __repr__(self) -> str:  # pragma: no cover
        return f"<AprobacionEnvio {self.id} ({self.estado})>"
