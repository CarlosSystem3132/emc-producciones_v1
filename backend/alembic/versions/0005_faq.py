"""Preguntas frecuentes gestionadas por el administrador.

El chat público responde automáticamente con estas entradas sin consumir
consultas de IA (ver `faq_service`).

Revision ID: 0005_faq
Revises: 0004_agentes_ia
Create Date: 2026-11-27
"""

from alembic import op
import sqlalchemy as sa

revision = "0005_faq"
down_revision = "0004_agentes_ia"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "faq",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("pregunta", sa.Text(), nullable=False),
        sa.Column("palabras_clave", sa.Text(), nullable=True),
        sa.Column("respuesta", sa.Text(), nullable=False),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("faq")
