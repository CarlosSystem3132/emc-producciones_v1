"""Motor de reservas de stands.

Reglas de negocio (ver `docs/06-reglas-de-reserva.md`):

- Flujo: disponible -> bloqueado_temporal (30 min) -> reservado -> vendido.
- Un stand no puede tener más de una reserva activa.
- La extensión es única (30 o 60 minutos) y debe registrar motivo.
- La liberación automática corre aunque el usuario cierre el navegador.
- Todo cambio de estado deja rastro (notificación + actividad).
"""

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.actividad import Actividad
from app.models.empresa import Contacto, Empresa
from app.models.enums import EstadoLead, EstadoNotificacion, OrigenRegistro, TipoActividad
from app.models.lead import Lead
from app.models.reserva import Reserva
from app.models.stand import Stand
from app.models.usuario import Usuario
from app.schemas.reserva import (
    ReservaCancelar,
    ReservaExtender,
    ReservaVender,
    ReservaWebCreate,
)
from app.services import empresa_service, notificacion_service

# Configuración del bloqueo temporal.
BLOQUEO_MINUTOS = 30
EXTENSIONES_MINUTOS = (30, 60)


class StandNoDisponibleError(Exception):
    """El stand no está disponible para reservarse."""


class ReservaNoEncontradaError(Exception):
    """La reserva indicada no existe o no es visible para el usuario."""


class ReservaInvalidaError(Exception):
    """La operación no es válida para el estado actual de la reserva."""


def _ahora() -> datetime:
    return datetime.now(timezone.utc)


def _registrar_cambio(
    db: Session,
    reserva: Reserva,
    usuario_id: uuid.UUID | None,
    descripcion: str,
    resultado: str,
) -> None:
    """Registra el cambio en el historial de actividades."""
    db.add(
        Actividad(
            empresa_id=reserva.empresa_id,
            lead_id=reserva.lead_id,
            usuario_id=usuario_id,
            tipo=TipoActividad.CAMBIO_ESTADO.value,
            descripcion=descripcion,
            resultado=resultado,
        )
    )


def _asignar_ejecutivo(db: Session) -> uuid.UUID | None:
    """Asigna el ejecutivo activo con menor carga de empresas."""
    ejecutivos = list(
        db.scalars(
            select(Usuario).where(
                Usuario.rol == "ejecutivo",
                Usuario.estado == "activo",
            )
        ).all()
    )
    if not ejecutivos:
        return None

    def carga(ejecutivo: Usuario) -> int:
        return len(ejecutivo.empresas_asignadas)

    return min(ejecutivos, key=carga).id


def crear_reserva_web(
    db: Session, datos: ReservaWebCreate
) -> tuple[Reserva, Empresa]:
    """Reserva pública de un stand: bloqueo temporal de 30 minutos.

    Crea (o actualiza) la empresa, registra el contacto, crea el lead
    en estado `reserva_temporal`, asigna un ejecutivo y notifica.
    """
    stand = db.scalar(
        select(Stand).where(Stand.codigo == datos.stand_codigo).with_for_update()
    )
    if stand is None:
        raise StandNoDisponibleError(f"El stand {datos.stand_codigo} no existe")
    if stand.estado != "disponible":
        raise StandNoDisponibleError(
            f"El stand {stand.codigo} no está disponible "
            f"(estado actual: {stand.estado})"
        )

    # Empresa: se reutiliza si ya existe (evita duplicidad).
    duplicado = empresa_service.buscar_duplicado(
        db, razon_social=datos.empresa.razon_social
    )
    if duplicado:
        empresa = db.get(Empresa, duplicado["empresa_id"])
    else:
        empresa = Empresa(
            **datos.empresa.model_dump(),
            estado=EstadoLead.RESERVA_TEMPORAL.value,
            origen=OrigenRegistro.WEB.value,
        )
        db.add(empresa)
        db.flush()

    # Contacto: se agrega si el correo/WhatsApp no está registrado;
    # si ya existe, se reutiliza para las comunicaciones.
    contacto_duplicado = empresa_service.buscar_duplicado(
        db,
        email=datos.contacto.email,
        whatsapp=datos.contacto.whatsapp,
        excluir_empresa_id=None,
    )
    contacto: Contacto | None = None
    if not contacto_duplicado:
        contacto = Contacto(**datos.contacto.model_dump(), empresa_id=empresa.id)
        db.add(contacto)
        db.flush()
    else:
        contacto = db.scalar(
            select(Contacto).where(Contacto.empresa_id == empresa.id).limit(1)
        )

    # Ejecutivo responsable (carga mínima).
    ejecutivo_id = empresa.ejecutivo_id or _asignar_ejecutivo(db)
    if empresa.ejecutivo_id is None and ejecutivo_id:
        empresa.ejecutivo_id = ejecutivo_id

    # Lead en estado reserva temporal.
    lead = Lead(
        empresa_id=empresa.id,
        ejecutivo_id=ejecutivo_id,
        origen=OrigenRegistro.WEB.value,
        rubro=datos.empresa.rubro,
        estado=EstadoLead.RESERVA_TEMPORAL.value,
    )
    db.add(lead)
    db.flush()

    # Reserva: bloqueo temporal de 30 minutos.
    inicio = _ahora()
    reserva = Reserva(
        empresa_id=empresa.id,
        lead_id=lead.id,
        stand_id=stand.id,
        ejecutivo_id=ejecutivo_id,
        estado="bloqueado",
        fecha_inicio=inicio,
        fecha_expiracion=inicio + timedelta(minutes=BLOQUEO_MINUTOS),
    )
    db.add(reserva)
    db.flush()

    # El stand queda bloqueado temporalmente.
    stand.estado = "bloqueado_temporal"
    stand.reserva_activa_id = reserva.id

    # Notificación al ejecutivo asignado (panel + correo + WhatsApp).
    notificacion_service.notificar_multicanal(
        db,
        usuario_id=ejecutivo_id,
        tipo="reserva",
        titulo=f"Nueva reserva temporal: stand {stand.codigo}",
        mensaje=(
            f"{empresa.razon_social} solicitó el stand {stand.codigo}. "
            f"Bloqueo de {BLOQUEO_MINUTOS} minutos (hasta "
            f"{reserva.fecha_expiracion:%H:%M} UTC)."
        ),
        referencia_id=reserva.id,
    )
    _registrar_cambio(
        db,
        reserva,
        usuario_id=ejecutivo_id,
        descripcion=f"Reserva web del stand {stand.codigo}",
        resultado=f"disponible -> bloqueado_temporal ({BLOQUEO_MINUTOS} min)",
    )

    db.commit()
    db.refresh(reserva)

    # Agente 4: comunicación inicial a la empresa (automática o por
    # confirmación, según configuración). El ejecutivo ya fue notificado
    # arriba, por eso `notificar=False` evita el duplicado.
    try:
        from app.services import agente_service

        agente_service.acciones_post_registro(
            db, empresa, contacto, lead, notificar=False
        )
    except Exception:  # noqa: BLE001 - la reserva no depende del agente
        import logging

        logging.getLogger("emc.api").exception(
            "Error en acciones post-registro (Agente 4)"
        )

    return reserva, empresa


def obtener_reserva(db: Session, reserva_id: uuid.UUID) -> Reserva:
    """Obtiene una reserva por id."""
    reserva = db.get(Reserva, reserva_id)
    if reserva is None:
        raise ReservaNoEncontradaError("Reserva no encontrada")
    return reserva


def es_responsable(reserva: Reserva, usuario: Usuario) -> bool:
    """El usuario es admin o el ejecutivo asignado a la reserva."""
    return usuario.rol == "admin" or reserva.ejecutivo_id == usuario.id


def listar_reservas(
    db: Session,
    usuario: Usuario,
    estado: str | None = None,
    stand_id: uuid.UUID | None = None,
    empresa_id: uuid.UUID | None = None,
    solo_mias: bool = False,
    skip: int = 0,
    limit: int = 100,
) -> list[Reserva]:
    """Lista reservas (el ejecutivo ve solo las suyas por defecto)."""
    consulta = select(Reserva).order_by(Reserva.created_at.desc())

    if usuario.rol == "ejecutivo":
        consulta = consulta.where(Reserva.ejecutivo_id == usuario.id)
    elif solo_mias:
        consulta = consulta.where(Reserva.ejecutivo_id == usuario.id)

    if estado:
        consulta = consulta.where(Reserva.estado == estado)
    if stand_id:
        consulta = consulta.where(Reserva.stand_id == stand_id)
    if empresa_id:
        consulta = consulta.where(Reserva.empresa_id == empresa_id)

    consulta = consulta.offset(skip).limit(min(limit, 500))
    return list(db.scalars(consulta).all())


def confirmar_reserva(
    db: Session, reserva: Reserva, usuario: Usuario
) -> Reserva:
    """Confirma la reserva (negociación activa) y detiene el conteo."""
    if reserva.estado != "bloqueado":
        raise ReservaInvalidaError(
            f"Solo se pueden confirmar reservas en estado 'bloqueado' "
            f"(estado actual: {reserva.estado})"
        )

    reserva.estado = "reservado"
    reserva.fecha_expiracion = None  # se detiene el conteo de 30 minutos

    stand = db.get(Stand, reserva.stand_id)
    if stand:
        stand.estado = "reservado"

    _registrar_cambio(
        db,
        reserva,
        usuario_id=usuario.id,
        descripcion="Reserva confirmada por el ejecutivo",
        resultado="bloqueado -> reservado",
    )
    notificacion_service.crear_notificacion(
        db,
        usuario_id=reserva.ejecutivo_id,
        tipo="reserva",
        titulo=f"Reserva confirmada: stand {stand.codigo if stand else ''}",
        mensaje="La reserva pasó a estado 'reservado' (negociación activa).",
        referencia_id=reserva.id,
        commit=False,
    )
    db.commit()
    db.refresh(reserva)
    return reserva


def extender_reserva(
    db: Session, reserva: Reserva, datos: ReservaExtender, usuario: Usuario
) -> Reserva:
    """Extiende la reserva una única vez por 30 o 60 minutos."""
    if reserva.estado not in ("bloqueado", "reservado"):
        raise ReservaInvalidaError(
            f"No se puede extender una reserva en estado '{reserva.estado}'"
        )
    if reserva.fecha_extension is not None:
        raise ReservaInvalidaError("La reserva ya fue extendida una sola vez")
    if datos.minutos not in EXTENSIONES_MINUTOS:
        raise ReservaInvalidaError(
            f"La extensión debe ser de {EXTENSIONES_MINUTOS[0]} o "
            f"{EXTENSIONES_MINUTOS[1]} minutos"
        )

    base = reserva.fecha_expiracion or _ahora()
    if base < _ahora():
        base = _ahora()
    reserva.fecha_extension = _ahora()
    reserva.motivo_extension = datos.motivo
    reserva.fecha_expiracion = base + timedelta(minutes=datos.minutos)

    _registrar_cambio(
        db,
        reserva,
        usuario_id=usuario.id,
        descripcion=f"Extensión de {datos.minutos} min: {datos.motivo}",
        resultado=f"nueva expiración {reserva.fecha_expiracion:%Y-%m-%d %H:%M} UTC",
    )
    db.commit()
    db.refresh(reserva)
    return reserva


def vender_reserva(
    db: Session, reserva: Reserva, datos: ReservaVender, usuario: Usuario
) -> Reserva:
    """Registra la venta del stand."""
    if reserva.estado != "reservado":
        raise ReservaInvalidaError(
            f"La venta requiere una reserva confirmada "
            f"(estado actual: {reserva.estado})"
        )

    reserva.estado = "vendido"
    reserva.monto = datos.monto
    reserva.comprobante_url = datos.comprobante_url
    reserva.contrato_url = datos.contrato_url
    reserva.fecha_expiracion = None

    stand = db.get(Stand, reserva.stand_id)
    if stand:
        stand.estado = "vendido"

    _registrar_cambio(
        db,
        reserva,
        usuario_id=usuario.id,
        descripcion="Venta confirmada",
        resultado=f"reservado -> vendido (monto {datos.monto})",
    )
    notificacion_service.crear_notificacion(
        db,
        usuario_id=reserva.ejecutivo_id,
        tipo="reserva",
        titulo=f"¡Stand vendido! {stand.codigo if stand else ''}",
        mensaje=f"Venta registrada por $us {datos.monto}.",
        referencia_id=reserva.id,
        commit=False,
    )
    db.commit()
    db.refresh(reserva)
    return reserva


def cancelar_reserva(
    db: Session, reserva: Reserva, datos: ReservaCancelar, usuario: Usuario
) -> Reserva:
    """Cancela la reserva y libera el stand."""
    if reserva.estado in ("vendido", "cancelado"):
        raise ReservaInvalidaError(
            f"No se puede cancelar una reserva en estado '{reserva.estado}'"
        )

    reserva.estado = "cancelado"
    reserva.fecha_expiracion = None

    stand = db.get(Stand, reserva.stand_id)
    if stand and stand.reserva_activa_id == reserva.id:
        stand.estado = "disponible"
        stand.reserva_activa_id = None

    _registrar_cambio(
        db,
        reserva,
        usuario_id=usuario.id,
        descripcion=f"Reserva cancelada: {datos.motivo or 'sin motivo registrado'}",
        resultado=f"-> cancelado; stand liberado",
    )
    db.commit()
    db.refresh(reserva)
    return reserva


def liberar_expiradas(db: Session) -> int:
    """Libera las reservas con bloqueo vencido.

    Devuelve la cantidad de reservas liberadas. Se ejecuta periódicamente
    (tarea de fondo) y también puede invocarse por n8n o el administrador.
    """
    ahora = _ahora()
    expiradas = list(
        db.scalars(
            select(Reserva).where(
                Reserva.estado == "bloqueado",
                Reserva.fecha_expiracion.is_not(None),
                Reserva.fecha_expiracion < ahora,
            )
        ).all()
    )

    for reserva in expiradas:
        reserva.estado = "expirado"
        stand = db.get(Stand, reserva.stand_id)
        if stand and stand.reserva_activa_id == reserva.id:
            stand.estado = "disponible"
            stand.reserva_activa_id = None

        _registrar_cambio(
            db,
            reserva,
            usuario_id=None,
            descripcion="Liberación automática por expiración del bloqueo",
            resultado="bloqueado -> expirado; stand disponible",
        )
        notificacion_service.crear_notificacion(
            db,
            usuario_id=reserva.ejecutivo_id,
            tipo="reserva",
            titulo="Reserva expirada",
            mensaje=(
                f"El bloqueo del stand "
                f"{stand.codigo if stand else '(sin stand)'} expiró y "
                f"volvió a estar disponible."
            ),
            referencia_id=reserva.id,
            commit=False,
        )
        # La oportunidad queda registrada para seguimiento posterior.
        if reserva.lead_id:
            lead = db.get(Lead, reserva.lead_id)
            if lead and lead.estado == EstadoLead.RESERVA_TEMPORAL.value:
                lead.estado = EstadoLead.CONTACTADO.value

    if expiradas:
        db.commit()
    return len(expiradas)
