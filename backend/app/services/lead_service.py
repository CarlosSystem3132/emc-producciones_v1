"""Servicio de leads y actividades del CRM.

Reglas aplicadas (ver `docs/02`, `docs/04` y `docs/05`):

- El ejecutivo solo ve sus leads (los propios o los de sus empresas).
- El administrador y presidencia ven todos (presidencia solo lectura).
- Todo cambio de estado y asignación queda registrado como actividad.
- Soft delete: los leads se desactivan, no se borran.
"""

import enum
import uuid

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.actividad import Actividad
from app.models.empresa import Empresa
from app.models.enums import EstadoLead, TipoActividad
from app.models.lead import Lead
from app.models.usuario import Usuario
from app.schemas.lead import (
    ActividadCreate,
    LeadCreate,
    LeadEstadoCambio,
    LeadUpdate,
)


class LeadNoEncontradoError(Exception):
    """El lead indicado no existe o no pertenece al usuario."""


class ActividadInvalidaError(Exception):
    """La actividad no tiene referencia a empresa ni a lead."""


class PermisoError(Exception):
    """El usuario no tiene permisos sobre el registro."""


def _es_gestion(usuario: Usuario) -> bool:
    return usuario.rol in ("admin", "presidencia")


def _desenumizar(valores: dict) -> dict:
    """Convierte enums de Pydantic a su valor plano para SQLAlchemy."""
    return {
        campo: (valor.value if isinstance(valor, enum.Enum) else valor)
        for campo, valor in valores.items()
    }


def _visibilidad_leads(usuario: Usuario):
    """Filtro de visibilidad de leads según el usuario."""
    if _es_gestion(usuario):
        return True
    return or_(
        Lead.ejecutivo_id == usuario.id,
        Lead.empresa.has(Empresa.ejecutivo_id == usuario.id),
        Lead.empresa.has(Empresa.creado_por == usuario.id),
    )


# ---------------------------------------------------------------------------
# Leads
# ---------------------------------------------------------------------------
def crear_lead(db: Session, datos: LeadCreate, usuario: Usuario) -> Lead:
    """Crea un lead. El ejecutivo queda asignado automáticamente."""
    if usuario.rol == "ejecutivo":
        if datos.ejecutivo_id and datos.ejecutivo_id != usuario.id:
            raise PermisoError("Un ejecutivo solo puede asignarse leads propios")
        ejecutivo_id = usuario.id
    else:
        ejecutivo_id = datos.ejecutivo_id

    lead = Lead(
        **_desenumizar(datos.model_dump(exclude={"ejecutivo_id", "estado"})),
        estado=datos.estado.value,
        ejecutivo_id=ejecutivo_id,
    )
    db.add(lead)
    db.commit()
    db.refresh(lead)
    return lead


def listar_leads(
    db: Session,
    usuario: Usuario,
    estado: str | None = None,
    prioridad: str | None = None,
    empresa_id: uuid.UUID | None = None,
    ejecutivo_id: uuid.UUID | None = None,
    busqueda: str | None = None,
    incluir_inactivos: bool = False,
    skip: int = 0,
    limit: int = 100,
) -> list[Lead]:
    """Lista leads según visibilidad del usuario."""
    consulta = (
        select(Lead).where(_visibilidad_leads(usuario)).order_by(Lead.created_at.desc())
    )
    if estado:
        consulta = consulta.where(Lead.estado == estado)
    if prioridad:
        consulta = consulta.where(Lead.prioridad == prioridad)
    if empresa_id:
        consulta = consulta.where(Lead.empresa_id == empresa_id)
    if ejecutivo_id and _es_gestion(usuario):
        consulta = consulta.where(Lead.ejecutivo_id == ejecutivo_id)
    if not incluir_inactivos:
        consulta = consulta.where(Lead.activo.is_(True))
    consulta = consulta.offset(skip).limit(min(limit, 500))
    return list(db.scalars(consulta).all())


def obtener_lead(db: Session, lead_id: uuid.UUID, usuario: Usuario) -> Lead:
    """Obtiene un lead visible para el usuario."""
    lead = db.get(Lead, lead_id)
    if lead is None or not lead.activo:
        raise LeadNoEncontradoError("Lead no encontrado")
    if not _es_gestion(usuario) and not (
        lead.ejecutivo_id == usuario.id
        or (lead.empresa and lead.empresa.ejecutivo_id == usuario.id)
    ):
        raise LeadNoEncontradoError("Lead no encontrado")
    return lead


def actualizar_lead(
    db: Session, lead: Lead, datos: LeadUpdate, usuario: Usuario
) -> Lead:
    """Actualiza un lead. La reasignación de ejecutivo es solo admin."""
    cambios = _desenumizar(datos.model_dump(exclude_unset=True))
    if "ejecutivo_id" in cambios and usuario.rol != "admin":
        raise PermisoError("Solo el administrador puede reasignar el ejecutivo")

    for campo, valor in cambios.items():
        setattr(lead, campo, valor)
    db.commit()
    db.refresh(lead)
    return lead


def cambiar_estado(
    db: Session, lead: Lead, datos: LeadEstadoCambio, usuario: Usuario
) -> Lead:
    """Cambia el estado del lead y registra la actividad en el historial."""
    estado_anterior = lead.estado
    lead.estado = datos.estado.value
    db.add(
        Actividad(
            empresa_id=lead.empresa_id,
            lead_id=lead.id,
            usuario_id=usuario.id,
            tipo=TipoActividad.CAMBIO_ESTADO.value,
            descripcion=datos.motivo,
            resultado=f"{estado_anterior} -> {lead.estado}",
        )
    )
    db.commit()
    db.refresh(lead)
    return lead


def desactivar_lead(db: Session, lead: Lead) -> None:
    """Soft delete de un lead."""
    lead.activo = False
    db.commit()


# ---------------------------------------------------------------------------
# Actividades (historial)
# ---------------------------------------------------------------------------
def crear_actividad(
    db: Session, datos: ActividadCreate, usuario: Usuario
) -> Actividad:
    """Registra una actividad en el historial de una empresa o lead."""
    if not datos.empresa_id and not datos.lead_id:
        raise ActividadInvalidaError(
            "La actividad debe referenciar una empresa o un lead"
        )

    actividad = Actividad(
        **datos.model_dump(exclude={"tipo"}),
        tipo=datos.tipo.value,
        usuario_id=usuario.id,
    )
    db.add(actividad)
    db.commit()
    db.refresh(actividad)
    return actividad


def listar_actividades(
    db: Session,
    usuario: Usuario,
    empresa_id: uuid.UUID | None = None,
    lead_id: uuid.UUID | None = None,
    skip: int = 0,
    limit: int = 200,
) -> list[Actividad]:
    """Lista el historial de actividades de una empresa o lead."""
    if not empresa_id and not lead_id:
        raise ActividadInvalidaError("Indica empresa_id o lead_id")

    consulta = select(Actividad).order_by(Actividad.created_at.desc())
    if empresa_id:
        consulta = consulta.where(Actividad.empresa_id == empresa_id)
    if lead_id:
        consulta = consulta.where(Actividad.lead_id == lead_id)

    # Visibilidad: el ejecutivo solo ve actividades de sus registros.
    if not _es_gestion(usuario):
        empresas_propias = select(Empresa.id).where(
            or_(Empresa.ejecutivo_id == usuario.id, Empresa.creado_por == usuario.id)
        )
        leads_propios = select(Lead.id).where(_visibilidad_leads(usuario))
        consulta = consulta.where(
            or_(
                Actividad.empresa_id.in_(empresas_propias),
                Actividad.lead_id.in_(leads_propios),
            )
        )

    consulta = consulta.offset(skip).limit(min(limit, 500))
    return list(db.scalars(consulta).all())
