"""Agrega `campana_id` a comunicaciones (trazabilidad y control de frecuencia
por campaña).

Revision ID: 0003_comunicaciones_campana
Revises: 0002_soft_delete
Create Date: 2026-11-26
"""

from alembic import op
import sqlalchemy as sa

revision = "0003_comunicaciones_campana"
down_revision = "0002_soft_delete"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "comunicaciones",
        sa.Column("campana_id", sa.Uuid(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_comunicaciones_campana_id_campanas",
        "comunicaciones",
        "campanas",
        ["campana_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "ix_comunicaciones_campana_id", "comunicaciones", ["campana_id"]
    )


def downgrade() -> None:
    op.drop_index("ix_comunicaciones_campana_id", table_name="comunicaciones")
    op.drop_constraint(
        "fk_comunicaciones_campana_id_campanas", "comunicaciones", type_="foreignkey"
    )
    op.drop_column("comunicaciones", "campana_id")
