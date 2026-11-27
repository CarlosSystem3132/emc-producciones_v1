"""Agentes de IA, estrategias, configuraciones por acción y aprobaciones
de envío. También agrega ámbito/creador a las plantillas.

Requerimientos 2026-11-27:
- El admin gestiona los agentes (objetivo, meta, reglas, prompt, modo).
- Flujos automáticos o con confirmación humana, configurable por acción.
- Plantillas globales (admin) y personales (ejecutivos).

Revision ID: 0004_agentes_ia
Revises: 0003_comunicaciones_campana
Create Date: 2026-11-27
"""

from alembic import op
import sqlalchemy as sa

revision = "0004_agentes_ia"
down_revision = "0003_comunicaciones_campana"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ------------------------------------------------------------------
    # agentes_ia — configuración editable desde el panel del admin
    # ------------------------------------------------------------------
    op.create_table(
        "agentes_ia",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("clave", sa.String(30), nullable=False),
        sa.Column("nombre", sa.String(120), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=True),
        sa.Column("objetivo", sa.Text(), nullable=True),
        sa.Column("meta", sa.Text(), nullable=True),
        sa.Column("reglas", sa.Text(), nullable=True),
        sa.Column("prompt_sistema", sa.Text(), nullable=True),
        sa.Column("modo", sa.String(20), nullable=False),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "modo IN ('automatico', 'confirmacion')", name="ck_agentes_ia_modo"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("clave", name="uq_agentes_ia_clave"),
    )

    # ------------------------------------------------------------------
    # estrategias — propuestas del Agente 1 con aprobación humana
    # ------------------------------------------------------------------
    op.create_table(
        "estrategias",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("agente_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("objetivo", sa.Text(), nullable=False),
        sa.Column("meta", sa.Text(), nullable=True),
        sa.Column("reglas", sa.Text(), nullable=True),
        sa.Column("propuesta", sa.Text(), nullable=False),
        sa.Column("estado", sa.String(20), nullable=False),
        sa.Column("aprobado_por", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("notas_admin", sa.Text(), nullable=True),
        sa.Column("fecha_aprobacion", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "estado IN ('propuesta', 'aprobada', 'rechazada')",
            name="ck_estrategias_estado",
        ),
        sa.ForeignKeyConstraint(
            ["agente_id"], ["agentes_ia.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["aprobado_por"], ["usuarios.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_estrategias_estado", "estrategias", ["estado"])

    # ------------------------------------------------------------------
    # configuraciones — modos por acción (automático / confirmación)
    # ------------------------------------------------------------------
    op.create_table(
        "configuraciones",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("clave", sa.String(80), nullable=False),
        sa.Column("valor", sa.String(255), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=True),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("clave", name="uq_configuraciones_clave"),
    )

    # ------------------------------------------------------------------
    # aprobaciones_envio — cola de confirmación del ejecutivo
    # ------------------------------------------------------------------
    op.create_table(
        "aprobaciones_envio",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("empresa_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("lead_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("plantilla_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("tipo", sa.String(30), nullable=False),
        sa.Column("canal", sa.String(20), nullable=False),
        sa.Column("contenido", sa.Text(), nullable=False),
        sa.Column("estado", sa.String(20), nullable=False),
        sa.Column("ejecutivo_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("creado_por", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("resuelto_por", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("fecha_resolucion", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "canal IN ('email', 'whatsapp')", name="ck_aprobaciones_envio_canal"
        ),
        sa.CheckConstraint(
            "estado IN ('pendiente', 'aprobado', 'rechazado')",
            name="ck_aprobaciones_envio_estado",
        ),
        sa.ForeignKeyConstraint(
            ["empresa_id"], ["empresas.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["lead_id"], ["leads.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["plantilla_id"], ["plantillas.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["ejecutivo_id"], ["usuarios.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["creado_por"], ["usuarios.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["resuelto_por"], ["usuarios.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_aprobaciones_envio_ejecutivo_id", "aprobaciones_envio", ["ejecutivo_id"]
    )
    op.create_index(
        "ix_aprobaciones_envio_estado", "aprobaciones_envio", ["estado"]
    )

    # ------------------------------------------------------------------
    # plantillas: ámbito (global del admin / personal del ejecutivo)
    # ------------------------------------------------------------------
    op.add_column(
        "plantillas",
        sa.Column("creado_por", sa.Uuid(as_uuid=True), nullable=True),
    )
    op.add_column(
        "plantillas",
        sa.Column(
            "ambito", sa.String(20), nullable=False, server_default="global"
        ),
    )
    op.create_foreign_key(
        "fk_plantillas_creado_por_usuarios",
        "plantillas",
        "usuarios",
        ["creado_por"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_check_constraint(
        "ck_plantillas_ambito",
        "plantillas",
        "ambito IN ('global', 'personal')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_plantillas_ambito", "plantillas", type_="check")
    op.drop_constraint(
        "fk_plantillas_creado_por_usuarios", "plantillas", type_="foreignkey"
    )
    op.drop_column("plantillas", "ambito")
    op.drop_column("plantillas", "creado_por")
    op.drop_table("aprobaciones_envio")
    op.drop_table("configuraciones")
    op.drop_table("estrategias")
    op.drop_table("agentes_ia")
