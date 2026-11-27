"""Esquema inicial: 15 tablas según docs/04-modelo-de-datos.md.

Revisión inicial del esquema comercial de EMC Producciones:
usuarios, empresas, contactos, leads, zonas, stands, paquetes,
paquete_stand, reservas, plantillas, campanas, comunicaciones,
actividades, documentos y notificaciones.

Revision ID: 0001_esquema_inicial
Revises:
Create Date: 2026-11-26
"""

from alembic import op
import sqlalchemy as sa

# Identificadores de revisión de Alembic.
revision = "0001_esquema_inicial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ------------------------------------------------------------------
    # usuarios
    # ------------------------------------------------------------------
    op.create_table(
        "usuarios",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("nombre_completo", sa.String(150), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("contrasena_hash", sa.String(255), nullable=False),
        sa.Column("telefono", sa.String(40), nullable=True),
        sa.Column("whatsapp", sa.String(40), nullable=True),
        sa.Column("correo_contacto", sa.String(255), nullable=True),
        sa.Column("cargo", sa.String(120), nullable=True),
        sa.Column("experiencia", sa.Text(), nullable=True),
        sa.Column("especialidad", sa.String(150), nullable=True),
        sa.Column("foto_url", sa.String(500), nullable=True),
        sa.Column("rol", sa.String(20), nullable=False),
        sa.Column("estado", sa.String(20), nullable=False),
        sa.Column("creado_por", sa.Uuid(as_uuid=True), nullable=True),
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
            "rol IN ('admin', 'ejecutivo', 'presidencia')",
            name="ck_usuarios_rol",
        ),
        sa.CheckConstraint(
            "estado IN ('activo', 'bloqueado', 'inactivo')",
            name="ck_usuarios_estado",
        ),
        sa.ForeignKeyConstraint(
            ["creado_por"], ["usuarios.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email", name="uq_usuarios_email"),
    )
    op.create_index("ix_usuarios_email", "usuarios", ["email"])

    # ------------------------------------------------------------------
    # empresas
    # ------------------------------------------------------------------
    op.create_table(
        "empresas",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("razon_social", sa.String(255), nullable=False),
        sa.Column("nombre_comercial", sa.String(255), nullable=True),
        sa.Column("rubro", sa.String(120), nullable=True),
        sa.Column("ciudad", sa.String(120), nullable=True),
        sa.Column("pais", sa.String(120), nullable=True),
        sa.Column("sitio_web", sa.String(300), nullable=True),
        sa.Column("linkedin", sa.String(300), nullable=True),
        sa.Column("facebook", sa.String(300), nullable=True),
        sa.Column("instagram", sa.String(300), nullable=True),
        sa.Column("tamano_empresa", sa.String(30), nullable=True),
        sa.Column("estado", sa.String(30), nullable=True),
        sa.Column("ejecutivo_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("origen", sa.String(30), nullable=True),
        sa.Column("creado_por", sa.Uuid(as_uuid=True), nullable=True),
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
        sa.ForeignKeyConstraint(
            ["ejecutivo_id"], ["usuarios.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["creado_por"], ["usuarios.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_empresas_ejecutivo_id", "empresas", ["ejecutivo_id"])
    op.create_index("ix_empresas_razon_social", "empresas", ["razon_social"])
    op.create_index("ix_empresas_rubro", "empresas", ["rubro"])

    # ------------------------------------------------------------------
    # contactos
    # ------------------------------------------------------------------
    op.create_table(
        "contactos",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("empresa_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("nombre", sa.String(150), nullable=False),
        sa.Column("cargo", sa.String(120), nullable=True),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("whatsapp", sa.String(40), nullable=True),
        sa.Column("telefono", sa.String(40), nullable=True),
        sa.Column("estado", sa.String(20), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "estado IN ('activo', 'inactivo')", name="ck_contactos_estado"
        ),
        sa.ForeignKeyConstraint(
            ["empresa_id"], ["empresas.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_contactos_empresa_id", "contactos", ["empresa_id"])

    # ------------------------------------------------------------------
    # zonas
    # ------------------------------------------------------------------
    op.create_table(
        "zonas",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("nombre", sa.String(120), nullable=False),
        sa.Column("tipo", sa.String(20), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=True),
        sa.Column("capacidad", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "tipo IN ('interior', 'exterior')", name="ck_zonas_tipo"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("nombre", name="uq_zonas_nombre"),
    )

    # ------------------------------------------------------------------
    # stands
    # ------------------------------------------------------------------
    op.create_table(
        "stands",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("codigo", sa.String(30), nullable=False),
        sa.Column("zona_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("tipo", sa.String(30), nullable=False),
        sa.Column("dimensiones", sa.String(120), nullable=True),
        sa.Column("precio_base", sa.Numeric(12, 2), nullable=True),
        sa.Column("descripcion", sa.Text(), nullable=True),
        sa.Column("estado", sa.String(30), nullable=False),
        sa.Column("ejecutivo_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("reserva_activa_id", sa.Uuid(as_uuid=True), nullable=True),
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
            "tipo IN ('stand', 'cancha', 'espacio_exterior')",
            name="ck_stands_tipo",
        ),
        sa.CheckConstraint(
            "estado IN ('disponible', 'bloqueado_temporal', 'reservado',"
            " 'vendido', 'no_disponible')",
            name="ck_stands_estado",
        ),
        sa.ForeignKeyConstraint(
            ["zona_id"], ["zonas.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["ejecutivo_id"], ["usuarios.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("codigo", name="uq_stands_codigo"),
    )
    op.create_index("ix_stands_codigo", "stands", ["codigo"])
    op.create_index("ix_stands_zona_id", "stands", ["zona_id"])
    op.create_index("ix_stands_estado", "stands", ["estado"])

    # ------------------------------------------------------------------
    # paquetes
    # ------------------------------------------------------------------
    op.create_table(
        "paquetes",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("nombre", sa.String(120), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=True),
        sa.Column("precio", sa.Numeric(12, 2), nullable=True),
        sa.Column("beneficios", sa.JSON(), nullable=True),
        sa.Column("condiciones", sa.Text(), nullable=True),
        sa.Column("estado", sa.String(20), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "estado IN ('activo', 'inactivo')", name="ck_paquetes_estado"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("nombre", name="uq_paquetes_nombre"),
    )

    # ------------------------------------------------------------------
    # paquete_stand (muchos a muchos)
    # ------------------------------------------------------------------
    op.create_table(
        "paquete_stand",
        sa.Column("paquete_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("stand_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["paquete_id"], ["paquetes.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["stand_id"], ["stands.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("paquete_id", "stand_id"),
    )

    # ------------------------------------------------------------------
    # leads
    # ------------------------------------------------------------------
    op.create_table(
        "leads",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("empresa_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("contacto_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("ejecutivo_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("origen", sa.String(30), nullable=True),
        sa.Column("rubro", sa.String(120), nullable=True),
        sa.Column("interes", sa.String(30), nullable=True),
        sa.Column("prioridad", sa.String(10), nullable=True),
        sa.Column("paquete_interes_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("stand_interes_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("estado", sa.String(30), nullable=False),
        sa.Column("proxima_accion", sa.Text(), nullable=True),
        sa.Column("fecha_proxima_accion", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "estado IN ('prospecto', 'contactado', 'interesado',"
            " 'propuesta_enviada', 'en_negociacion', 'reserva_temporal',"
            " 'reservado', 'vendido', 'descartado')",
            name="ck_leads_estado",
        ),
        sa.CheckConstraint(
            "prioridad IN ('alta', 'media', 'baja')", name="ck_leads_prioridad"
        ),
        sa.ForeignKeyConstraint(
            ["empresa_id"], ["empresas.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["contacto_id"], ["contactos.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["ejecutivo_id"], ["usuarios.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["paquete_interes_id"], ["paquetes.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["stand_interes_id"], ["stands.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_leads_ejecutivo_id", "leads", ["ejecutivo_id"])
    op.create_index("ix_leads_empresa_id", "leads", ["empresa_id"])
    op.create_index("ix_leads_estado", "leads", ["estado"])

    # ------------------------------------------------------------------
    # reservas
    # ------------------------------------------------------------------
    op.create_table(
        "reservas",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("empresa_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("lead_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("stand_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("ejecutivo_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("estado", sa.String(20), nullable=False),
        sa.Column("fecha_inicio", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fecha_expiracion", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fecha_extension", sa.DateTime(timezone=True), nullable=True),
        sa.Column("motivo_extension", sa.String(300), nullable=True),
        sa.Column("monto", sa.Numeric(12, 2), nullable=True),
        sa.Column("comprobante_url", sa.String(500), nullable=True),
        sa.Column("contrato_url", sa.String(500), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "estado IN ('bloqueado', 'reservado', 'vendido', 'expirado',"
            " 'cancelado')",
            name="ck_reservas_estado",
        ),
        sa.ForeignKeyConstraint(
            ["empresa_id"], ["empresas.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["lead_id"], ["leads.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["stand_id"], ["stands.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["ejecutivo_id"], ["usuarios.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_reservas_stand_id", "reservas", ["stand_id"])
    op.create_index("ix_reservas_empresa_id", "reservas", ["empresa_id"])
    op.create_index("ix_reservas_ejecutivo_id", "reservas", ["ejecutivo_id"])
    op.create_index("ix_reservas_estado", "reservas", ["estado"])

    # ------------------------------------------------------------------
    # plantillas
    # ------------------------------------------------------------------
    op.create_table(
        "plantillas",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("nombre", sa.String(150), nullable=False),
        sa.Column("tipo", sa.String(30), nullable=False),
        sa.Column("canal", sa.String(20), nullable=False),
        sa.Column("contenido", sa.Text(), nullable=False),
        sa.Column("estado", sa.String(20), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "tipo IN ('invitacion', 'propuesta', 'contrato', 'nutricion')",
            name="ck_plantillas_tipo",
        ),
        sa.CheckConstraint(
            "canal IN ('email', 'whatsapp', 'pdf')", name="ck_plantillas_canal"
        ),
        sa.CheckConstraint(
            "estado IN ('activa', 'inactiva')", name="ck_plantillas_estado"
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # ------------------------------------------------------------------
    # campanas
    # ------------------------------------------------------------------
    op.create_table(
        "campanas",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("nombre", sa.String(150), nullable=False),
        sa.Column("segmento", sa.String(150), nullable=True),
        sa.Column("plantilla_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("canal", sa.String(20), nullable=False),
        sa.Column("estado", sa.String(20), nullable=False),
        sa.Column("fecha_inicio", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fecha_fin", sa.DateTime(timezone=True), nullable=True),
        sa.Column("limite_diario", sa.Integer(), nullable=True),
        sa.Column("creado_por", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "canal IN ('email', 'whatsapp')", name="ck_campanas_canal"
        ),
        sa.CheckConstraint(
            "estado IN ('borrador', 'aprobada', 'enviando', 'finalizada')",
            name="ck_campanas_estado",
        ),
        sa.ForeignKeyConstraint(
            ["plantilla_id"], ["plantillas.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["creado_por"], ["usuarios.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # ------------------------------------------------------------------
    # comunicaciones
    # ------------------------------------------------------------------
    op.create_table(
        "comunicaciones",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("empresa_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("lead_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("contacto_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("canal", sa.String(20), nullable=False),
        sa.Column("plantilla_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("contenido", sa.Text(), nullable=True),
        sa.Column("estado", sa.String(20), nullable=False),
        sa.Column("agente", sa.String(60), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "canal IN ('email', 'whatsapp', 'chat')",
            name="ck_comunicaciones_canal",
        ),
        sa.CheckConstraint(
            "estado IN ('enviado', 'entregado', 'leido', 'respondido', 'error')",
            name="ck_comunicaciones_estado",
        ),
        sa.ForeignKeyConstraint(
            ["empresa_id"], ["empresas.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["lead_id"], ["leads.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["contacto_id"], ["contactos.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["plantilla_id"], ["plantillas.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_comunicaciones_empresa_id", "comunicaciones", ["empresa_id"])
    op.create_index("ix_comunicaciones_lead_id", "comunicaciones", ["lead_id"])

    # ------------------------------------------------------------------
    # actividades
    # ------------------------------------------------------------------
    op.create_table(
        "actividades",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("empresa_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("lead_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("usuario_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("tipo", sa.String(20), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=True),
        sa.Column("resultado", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "tipo IN ('llamada', 'nota', 'correo', 'whatsapp', 'reunion',"
            " 'cambio_estado')",
            name="ck_actividades_tipo",
        ),
        sa.ForeignKeyConstraint(
            ["empresa_id"], ["empresas.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["lead_id"], ["leads.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["usuario_id"], ["usuarios.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_actividades_empresa_id", "actividades", ["empresa_id"])
    op.create_index("ix_actividades_lead_id", "actividades", ["lead_id"])
    op.create_index("ix_actividades_usuario_id", "actividades", ["usuario_id"])

    # ------------------------------------------------------------------
    # documentos
    # ------------------------------------------------------------------
    op.create_table(
        "documentos",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("empresa_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("lead_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("tipo", sa.String(20), nullable=False),
        sa.Column("nombre", sa.String(255), nullable=False),
        sa.Column("url", sa.String(500), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "tipo IN ('propuesta', 'contrato', 'comprobante')",
            name="ck_documentos_tipo",
        ),
        sa.ForeignKeyConstraint(
            ["empresa_id"], ["empresas.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["lead_id"], ["leads.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_documentos_empresa_id", "documentos", ["empresa_id"])
    op.create_index("ix_documentos_lead_id", "documentos", ["lead_id"])

    # ------------------------------------------------------------------
    # notificaciones
    # ------------------------------------------------------------------
    op.create_table(
        "notificaciones",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("usuario_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("tipo", sa.String(30), nullable=False),
        sa.Column("titulo", sa.String(200), nullable=False),
        sa.Column("mensaje", sa.Text(), nullable=False),
        sa.Column("canal", sa.String(20), nullable=False),
        sa.Column("estado", sa.String(20), nullable=False),
        sa.Column("referencia_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "canal IN ('panel', 'email', 'whatsapp')",
            name="ck_notificaciones_canal",
        ),
        sa.CheckConstraint(
            "estado IN ('pendiente', 'enviado', 'leido')",
            name="ck_notificaciones_estado",
        ),
        sa.ForeignKeyConstraint(
            ["usuario_id"], ["usuarios.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_notificaciones_usuario_id", "notificaciones", ["usuario_id"]
    )


def downgrade() -> None:
    op.drop_table("notificaciones")
    op.drop_table("documentos")
    op.drop_table("actividades")
    op.drop_table("comunicaciones")
    op.drop_table("campanas")
    op.drop_table("plantillas")
    op.drop_table("reservas")
    op.drop_table("leads")
    op.drop_table("paquete_stand")
    op.drop_table("paquetes")
    op.drop_table("stands")
    op.drop_table("zonas")
    op.drop_table("contactos")
    op.drop_table("empresas")
    op.drop_table("usuarios")
