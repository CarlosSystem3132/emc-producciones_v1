"""Modelo de preguntas frecuentes del chat público."""

from sqlalchemy import Boolean, CheckConstraint, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import CreatedAtMixin


class Faq(CreatedAtMixin, Base):
    """Pregunta frecuente con respuesta automática.

    El chat público responde con estas entradas sin consultar a la IA.
    `palabras_clave` ayuda al emparejamiento (separadas por comas).
    """

    __tablename__ = "faq"
    __table_args__ = ()

    pregunta: Mapped[str] = mapped_column(Text, nullable=False)
    palabras_clave: Mapped[str | None] = mapped_column(Text)
    respuesta: Mapped[str] = mapped_column(Text, nullable=False)
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Faq {self.id}: {self.pregunta[:30]}>"
