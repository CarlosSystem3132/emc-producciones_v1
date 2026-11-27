"""Soft delete en empresas y leads (columna `activo`).

Convención de `docs/04`: usar soft delete para usuarios, empresas y
leads cuando corresponda.

Revision ID: 0002_soft_delete
Revises: 0001_esquema_inicial
Create Date: 2026-11-26
"""

from alembic import op
import sqlalchemy as sa

revision = "0002_soft_delete"
down_revision = "0001_esquema_inicial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "empresas",
        sa.Column(
            "activo", sa.Boolean(), nullable=False, server_default=sa.text("true")
        ),
    )
    op.add_column(
        "leads",
        sa.Column(
            "activo", sa.Boolean(), nullable=False, server_default=sa.text("true")
        ),
    )
    op.create_index("ix_empresas_activo", "empresas", ["activo"])
    op.create_index("ix_leads_activo", "leads", ["activo"])


def downgrade() -> None:
    op.drop_index("ix_leads_activo", table_name="leads")
    op.drop_index("ix_empresas_activo", table_name="empresas")
    op.drop_column("leads", "activo")
    op.drop_column("empresas", "activo")
