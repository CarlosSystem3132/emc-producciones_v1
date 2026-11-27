"""Servicio de comunicación comercial: envíos, control de frecuencia,
propuestas PDF y registro de comunicaciones.

Reglas (ver `docs/02`, `docs/05` y Decisión 4 de `docs/11`):

- Todo envío requiere revisión humana previa (el contenido se renderiza
  y puede ajustarse antes de enviar).
- Control de frecuencia: no se envía más de una comunicación al mismo
  destino por el mismo canal dentro de `MIN_HORAS_ENTRE_ENVIOS`.
- El envío real lo ejecuta n8n (Gmail / WhatsApp Cloud API); aquí se
  prepara el mensaje, se registra la comunicación y se notifica a n8n.
- Toda comunicación queda registrada con su estado y agente.
"""

import os
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.comunicacion import Comunicacion
from app.models.documento import Documento
from app.models.empresa import Contacto, Empresa
from app.models.lead import Lead
from app.models.paquete import Paquete
from app.models.stand import Stand
from app.models.usuario import Usuario
from app.schemas.comunicacion import (
    ComunicacionCallback,
    ComunicacionEnviar,
    PropuestaRequest,
)
from app.services import plantilla_service
from app.services.plantilla_service import PlantillaNoEncontradaError

EVENTO = plantilla_service.EVENTO


class ComunicacionInvalidaError(Exception):
    """Faltan datos para realizar el envío."""


class FrecuenciaError(Exception):
    """Se respeta el control de frecuencia: intente más tarde."""


class DestinoError(Exception):
    """El contacto no tiene destino para el canal indicado."""


class DocumentoNoEncontradoError(Exception):
    """El documento indicado no existe."""


def _ahora() -> datetime:
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# Control de frecuencia
# ---------------------------------------------------------------------------
def verificar_frecuencia(
    db: Session, empresa_id: uuid.UUID, canal: str
) -> None:
    """Lanza FrecuenciaError si el destino fue contactado hace poco."""
    desde = _ahora() - timedelta(hours=settings.min_horas_entre_envios)
    reciente = db.scalar(
        select(Comunicacion.id)
        .where(
            Comunicacion.empresa_id == empresa_id,
            Comunicacion.canal == canal,
            Comunicacion.estado != "error",
            Comunicacion.created_at >= desde,
        )
        .limit(1)
    )
    if reciente:
        raise FrecuenciaError(
            f"La empresa ya recibió una comunicación por {canal} en las "
            f"últimas {settings.min_horas_entre_envios} horas. "
            f"Respeta la frecuencia de contacto."
        )


def _destino_para_canal(
    contacto: Contacto | None, empresa: Empresa, canal: str
) -> str:
    """Correo o WhatsApp destino para el canal indicado."""
    if canal == "email":
        destino = contacto.email if contacto else None
        if not destino or "@" not in destino:
            raise DestinoError("El contacto no tiene un correo válido")
        return destino
    destino = (contacto.whatsapp if contacto else None) or (contacto.telefono if contacto else None)
    if not destino:
        raise DestinoError("El contacto no tiene WhatsApp ni teléfono registrado")
    return destino


# ---------------------------------------------------------------------------
# Envío de comunicaciones
# ---------------------------------------------------------------------------
def enviar_comunicacion(
    db: Session,
    datos: ComunicacionEnviar,
    usuario: Usuario | None,
    campana_id: uuid.UUID | None = None,
) -> Comunicacion:
    """Renderiza, registra y despacha una comunicación vía n8n."""
    plantilla = plantilla_service.obtener_plantilla(db, datos.plantilla_id)
    if plantilla.estado != "activa":
        raise ComunicacionInvalidaError("La plantilla no está activa")

    empresa = db.get(Empresa, datos.empresa_id)
    if empresa is None:
        raise ComunicacionInvalidaError("La empresa no existe")

    contacto = None
    if datos.contacto_id:
        contacto = db.get(Contacto, datos.contacto_id)
    if contacto is None:
        contacto = db.scalar(
            select(Contacto).where(Contacto.empresa_id == empresa.id).limit(1)
        )

    lead = db.get(Lead, datos.lead_id) if datos.lead_id else None

    verificar_frecuencia(db, empresa.id, datos.canal)
    destino = _destino_para_canal(contacto, empresa, datos.canal)

    contexto = plantilla_service.construir_contexto(
        empresa=empresa, contacto=contacto, lead=lead, ejecutivo=usuario
    )
    contenido = datos.contenido_override or plantilla_service.renderizar(
        plantilla.contenido, contexto
    )

    comunicacion = Comunicacion(
        empresa_id=empresa.id,
        lead_id=lead.id if lead else None,
        contacto_id=contacto.id if contacto else None,
        canal=datos.canal,
        plantilla_id=plantilla.id,
        campana_id=campana_id,
        contenido=contenido,
        estado="pendiente",
        agente=f"usuario:{usuario.id}" if usuario else "sistema",
    )
    db.add(comunicacion)
    db.commit()
    db.refresh(comunicacion)

    # Despacho real por n8n (Gmail / WhatsApp Cloud API).
    if not settings.n8n_webhook_comunicacion:
        # Sin webhook configurado la comunicación queda pendiente de envío.
        return comunicacion

    try:
        respuesta = httpx.post(
            settings.n8n_webhook_comunicacion,
            json={
                "comunicacion_id": str(comunicacion.id),
                "canal": datos.canal,
                "destino": destino,
                "contenido": contenido,
                "empresa": empresa.razon_social,
                "contacto": contacto.nombre if contacto else None,
                "evento": EVENTO,
            },
            timeout=15.0,
        )
        respuesta.raise_for_status()
        comunicacion.estado = "enviado"
    except Exception:  # noqa: BLE001 - el fallo se refleja en el estado
        comunicacion.estado = "error"

    db.commit()
    db.refresh(comunicacion)
    return comunicacion


def actualizar_estado_comunicacion(
    db: Session, datos: ComunicacionCallback
) -> Comunicacion:
    """Callback de n8n: actualiza el estado de entrega de la comunicación."""
    comunicacion = db.get(Comunicacion, datos.comunicacion_id)
    if comunicacion is None:
        raise ComunicacionInvalidaError("La comunicación no existe")
    comunicacion.estado = datos.estado
    db.commit()
    db.refresh(comunicacion)
    return comunicacion


def listar_comunicaciones(
    db: Session,
    empresa_id: uuid.UUID | None = None,
    lead_id: uuid.UUID | None = None,
    canal: str | None = None,
    estado: str | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[Comunicacion]:
    """Lista el registro de comunicaciones."""
    consulta = select(Comunicacion).order_by(Comunicacion.created_at.desc())
    if empresa_id:
        consulta = consulta.where(Comunicacion.empresa_id == empresa_id)
    if lead_id:
        consulta = consulta.where(Comunicacion.lead_id == lead_id)
    if canal:
        consulta = consulta.where(Comunicacion.canal == canal)
    if estado:
        consulta = consulta.where(Comunicacion.estado == estado)
    consulta = consulta.offset(skip).limit(min(limit, 500))
    return list(db.scalars(consulta).all())


# ---------------------------------------------------------------------------
# Propuestas comerciales en PDF
# ---------------------------------------------------------------------------
def generar_propuesta_pdf(
    db: Session, datos: PropuestaRequest, usuario: Usuario
) -> Documento:
    """Genera una propuesta comercial personalizada en PDF."""
    try:
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_JUSTIFY
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import cm
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    except ImportError as error:  # pragma: no cover
        raise ComunicacionInvalidaError(
            "Falta la dependencia reportlab para generar PDF"
        ) from error

    empresa = db.get(Empresa, datos.empresa_id)
    if empresa is None:
        raise ComunicacionInvalidaError("La empresa no existe")
    lead = db.get(Lead, datos.lead_id) if datos.lead_id else None
    stand = db.get(Stand, datos.stand_id) if datos.stand_id else None
    paquete = db.get(Paquete, datos.paquete_id) if datos.paquete_id else None
    contacto = db.scalar(
        select(Contacto).where(Contacto.empresa_id == empresa.id).limit(1)
    )

    precio = datos.precio_ofrecido
    if precio is None and stand is not None and stand.precio_base is not None:
        precio = Decimal(stand.precio_base)

    # ------------------------------------------------------------------
    # Documento PDF
    # ------------------------------------------------------------------
    os.makedirs(settings.storage_dir, exist_ok=True)
    nombre_archivo = f"propuesta-{empresa.razon_social[:30].replace(' ', '_')}-{uuid.uuid4().hex[:8]}.pdf"
    ruta = os.path.join(settings.storage_dir, nombre_archivo)

    estilos = getSampleStyleSheet()
    cuerpo = ParagraphStyle(
        "cuerpo",
        parent=estilos["BodyText"],
        alignment=TA_JUSTIFY,
        spaceAfter=10,
    )
    titulo = ParagraphStyle(
        "titulo",
        parent=estilos["Heading1"],
        textColor=colors.HexColor("#0e1015"),
        spaceAfter=4,
    )
    subtitulo = ParagraphStyle(
        "subtitulo",
        parent=estilos["Heading2"],
        textColor=colors.HexColor("#b98600"),
        spaceBefore=14,
    )

    doc = SimpleDocTemplate(
        ruta,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title=f"Propuesta comercial — {empresa.razon_social}",
        author="EMC Producciones",
    )

    elementos = [
        Paragraph("EMC PRODUCCIONES", titulo),
        Paragraph(f"Propuesta comercial · {EVENTO}", estilos["Normal"]),
        Spacer(1, 14),
        Paragraph(f"Estimados {empresa.razon_social}", subtitulo),
        Paragraph(
            "Agradecemos su interés en participar de la "
            f"<b>{EVENTO}</b>, la feria de referencia del sector "
            "inmobiliario y de construcción en El Alto. A continuación "
            "presentamos nuestra propuesta comercial personalizada.",
            cuerpo,
        ),
    ]

    filas = [
        ["Empresa", empresa.razon_social],
        ["Rubro", empresa.rubro or "—"],
        ["Ciudad", empresa.ciudad or "—"],
    ]
    if contacto is not None:
        filas.append(["Contacto", f"{contacto.nombre} ({contacto.cargo or '—'})"])
    if stand is not None:
        filas.append(["Stand ofrecido", f"{stand.codigo} · {stand.dimensiones or '—'}"])
    if paquete is not None:
        filas.append(["Paquete", paquete.nombre])
    if precio is not None:
        filas.append(["Inversión", f"$us {precio:,.2f}"])
    filas.append(["Vigencia", f"{datos.vigencia_dias} días calendario"])

    tabla = Table(filas, colWidths=[5 * cm, 11 * cm])
    tabla.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f4f6f9")),
                ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#334155")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e4e7ee")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
            ]
        )
    )
    elementos.extend([tabla, Spacer(1, 14)])

    if datos.condiciones:
        elementos.append(Paragraph("Condiciones comerciales", subtitulo))
        elementos.append(Paragraph(datos.condiciones, cuerpo))
    if paquete is not None and paquete.beneficios:
        elementos.append(Paragraph("Beneficios del paquete", subtitulo))
        for beneficio in paquete.beneficios:
            elementos.append(Paragraph(f"• {beneficio}", cuerpo))

    elementos.append(Paragraph("Contacto del ejecutivo", subtitulo))
    elementos.append(
        Paragraph(
            f"<b>{usuario.nombre_completo}</b> · {usuario.cargo or 'Ejecutivo de ventas'}<br/>"
            f"WhatsApp: {usuario.whatsapp or '—'} · Correo: "
            f"{usuario.correo_contacto or usuario.email}",
            cuerpo,
        )
    )
    elementos.append(
        Paragraph(
            "Quedamos a su disposición para coordinar una reunión y "
            "resolver cualquier consulta.",
            cuerpo,
        )
    )

    doc.build(elementos)

    # Registro en la tabla de documentos.
    documento = Documento(
        empresa_id=empresa.id,
        lead_id=lead.id if lead else None,
        tipo="propuesta",
        nombre=nombre_archivo,
        url=f"{settings.api_v1_prefix}/comunicaciones/documentos/{{id}}/descargar",
    )
    db.add(documento)
    db.commit()
    db.refresh(documento)

    # La URL pública apunta al id real del documento.
    documento.url = (
        f"{settings.api_v1_prefix}/comunicaciones/documentos/{documento.id}/descargar"
    )
    db.commit()
    db.refresh(documento)
    return documento


def ruta_documento(documento: Documento) -> str:
    """Ruta local del archivo de un documento."""
    ruta = os.path.join(settings.storage_dir, documento.nombre)
    if not os.path.exists(ruta):
        raise DocumentoNoEncontradoError("El archivo del documento no existe")
    return ruta


def listar_documentos(
    db: Session,
    empresa_id: uuid.UUID | None = None,
    lead_id: uuid.UUID | None = None,
) -> list[Documento]:
    """Lista los documentos generados."""
    consulta = select(Documento).order_by(Documento.created_at.desc())
    if empresa_id:
        consulta = consulta.where(Documento.empresa_id == empresa_id)
    if lead_id:
        consulta = consulta.where(Documento.lead_id == lead_id)
    return list(db.scalars(consulta.limit(200)).all())
