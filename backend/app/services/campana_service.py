"""Servicio de campañas de difusión comercial.

Reglas (Decisión 4 de `docs/11`): las campañas requieren **aprobación
humana** antes de enviarse. El flujo es:

    borrador -> aprobada (revisión humana) -> enviando -> finalizada

Segmentos soportados en `segmento`:
- `todos`            : todas las empresas activas con contacto.
- `leads:<estado>`   : empresas de los leads en ese estado.
- `empresas:<rubro>` : empresas de ese rubro.

El envío real lo ejecuta n8n; aquí se resuelven los destinatarios, se
respeta el límite diario y se registra cada comunicación.
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.comunicacion import Campana, Comunicacion
from app.models.empresa import Contacto, Empresa
from app.models.lead import Lead
from app.models.usuario import Usuario
from app.schemas.comunicacion import (
    CampanaCreate,
    CampanaEnvioResultado,
    CampanaUpdate,
    ComunicacionEnviar,
)
from app.services import comunicacion_service, plantilla_service
from app.services.comunicacion_service import (
    ComunicacionInvalidaError,
    DestinoError,
    FrecuenciaError,
)


class CampanaNoEncontradaError(Exception):
    """La campaña indicada no existe."""


class CampanaInvalidaError(Exception):
    """Operación no válida para el estado actual de la campaña."""


def crear_campana(
    db: Session, datos: CampanaCreate, usuario: Usuario
) -> Campana:
    """Crea una campaña en estado borrador."""
    # Valida que la plantilla exista y el canal coincida.
    plantilla_service.obtener_plantilla(db, datos.plantilla_id)

    campana = Campana(**datos.model_dump(), estado="borrador", creado_por=usuario.id)
    db.add(campana)
    db.commit()
    db.refresh(campana)
    return campana


def listar_campanas(
    db: Session, estado: str | None = None
) -> list[Campana]:
    """Lista las campañas."""
    consulta = select(Campana).order_by(Campana.created_at.desc())
    if estado:
        consulta = consulta.where(Campana.estado == estado)
    return list(db.scalars(consulta).all())


def obtener_campana(db: Session, campana_id: uuid.UUID) -> Campana:
    """Obtiene una campaña por id."""
    campana = db.get(Campana, campana_id)
    if campana is None:
        raise CampanaNoEncontradaError("Campaña no encontrada")
    return campana


def actualizar_campana(
    db: Session, campana: Campana, datos: CampanaUpdate
) -> Campana:
    """Edita una campaña (solo en estado borrador)."""
    if campana.estado != "borrador":
        raise CampanaInvalidaError("Solo se pueden editar campañas en borrador")
    for campo, valor in datos.model_dump(exclude_unset=True).items():
        setattr(campana, campo, valor)
    db.commit()
    db.refresh(campana)
    return campana


def eliminar_campana(db: Session, campana: Campana) -> None:
    """Elimina una campaña (solo borradores sin envíos)."""
    if campana.estado not in ("borrador", "finalizada"):
        raise CampanaInvalidaError("Solo se pueden eliminar campañas en borrador")
    db.delete(campana)
    db.commit()


def aprobar_campana(db: Session, campana: Campana, usuario: Usuario) -> Campana:
    """Aprueba una campaña (revisión humana obligatoria, Decisión 4)."""
    if campana.estado != "borrador":
        raise CampanaInvalidaError(
            f"Solo se pueden aprobar campañas en borrador (estado: {campana.estado})"
        )
    campana.estado = "aprobada"
    db.commit()
    db.refresh(campana)
    return campana


# ---------------------------------------------------------------------------
# Resolución de destinatarios
# ---------------------------------------------------------------------------
def _destinatarios(db: Session, campana: Campana) -> list[tuple[Empresa, Contacto]]:
    """Resuelve los destinatarios según el segmento de la campaña."""
    segmento = (campana.segmento or "todos").strip()

    if segmento.startswith("leads:"):
        estado_lead = segmento.split(":", 1)[1].strip()
        empresa_ids = select(Lead.empresa_id).where(
            Lead.estado == estado_lead, Lead.activo.is_(True)
        )
        consulta = (
            select(Empresa, Contacto)
            .join(Contacto, Contacto.empresa_id == Empresa.id)
            .where(Empresa.id.in_(empresa_ids), Empresa.activo.is_(True))
        )
    elif segmento.startswith("empresas:"):
        rubro = segmento.split(":", 1)[1].strip()
        consulta = (
            select(Empresa, Contacto)
            .join(Contacto, Contacto.empresa_id == Empresa.id)
            .where(
                Empresa.rubro.ilike(f"%{rubro}%"),
                Empresa.activo.is_(True),
            )
        )
    else:
        consulta = (
            select(Empresa, Contacto)
            .join(Contacto, Contacto.empresa_id == Empresa.id)
            .where(Empresa.activo.is_(True))
        )

    return [(fila[0], fila[1]) for fila in db.execute(consulta).all()]


def _envios_hoy(db: Session, campana_id: uuid.UUID) -> int:
    """Cantidad de comunicaciones enviadas hoy por la campaña."""
    inicio_dia = datetime.now(timezone.utc).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    return db.scalar(
        select(func.count(Comunicacion.id)).where(
            Comunicacion.campana_id == campana_id,
            Comunicacion.created_at >= inicio_dia,
        )
    ) or 0


def enviar_campana(
    db: Session, campana: Campana, usuario: Usuario
) -> CampanaEnvioResultado:
    """Ejecuta el envío de una campaña aprobada.

    Respeta el límite diario y el control de frecuencia por destino.
    """
    if campana.estado != "aprobada":
        raise CampanaInvalidaError(
            "La campaña debe estar aprobada (revisión humana) antes de enviarse"
        )

    campana.estado = "enviando"
    db.commit()

    destinatarios = _destinatarios(db, campana)
    enviados = 0
    omitidos = 0
    errores = 0

    for empresa, contacto in destinatarios:
        if campana.limite_diario and _envios_hoy(db, campana.id) >= campana.limite_diario:
            break

        # Destino válido para el canal.
        if campana.canal == "email" and not contacto.email:
            omitidos += 1
            continue
        if campana.canal == "whatsapp" and not (
            contacto.whatsapp or contacto.telefono
        ):
            omitidos += 1
            continue

        try:
            comunicacion_service.enviar_comunicacion(
                db,
                ComunicacionEnviar(
                    plantilla_id=campana.plantilla_id,
                    empresa_id=empresa.id,
                    contacto_id=contacto.id,
                    canal=campana.canal,
                ),
                usuario,
                campana_id=campana.id,
            )
            enviados += 1
        except FrecuenciaError:
            omitidos += 1
        except (DestinoError, ComunicacionInvalidaError):
            omitidos += 1
        except Exception:  # noqa: BLE001 - un fallo no detiene la campaña
            errores += 1

    # Finaliza si no quedan destinatarios pendientes por el límite diario.
    if not campana.limite_diario or _envios_hoy(db, campana.id) < campana.limite_diario:
        campana.estado = "finalizada"
        db.commit()
        db.refresh(campana)

    return CampanaEnvioResultado(
        campana_id=campana.id,
        destinatarios=len(destinatarios),
        enviados=enviados,
        omitidos_frecuencia=omitidos,
        errores=errores,
        detalle=(
            f"Procesados {len(destinatarios)} destinatarios: {enviados} enviados, "
            f"{omitidos} omitidos, {errores} con error."
        ),
    )
