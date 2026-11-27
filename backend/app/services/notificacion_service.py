"""Servicio de notificaciones a usuarios (panel, email, WhatsApp).

Las notificaciones de email/WhatsApp se despachan después vía n8n;
aquí solo se registran y se sirven en el panel.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import EstadoNotificacion
from app.models.notificacion import Notificacion


def crear_notificacion(
    db: Session,
    usuario_id: uuid.UUID,
    tipo: str,
    titulo: str,
    mensaje: str,
    canal: str = "panel",
    referencia_id: uuid.UUID | None = None,
    commit: bool = True,
) -> Notificacion | None:
    """Crea una notificación. Devuelve None si no hay destinatario."""
    if usuario_id is None:
        return None

    notificacion = Notificacion(
        usuario_id=usuario_id,
        tipo=tipo,
        titulo=titulo,
        mensaje=mensaje,
        canal=canal,
        estado=EstadoNotificacion.PENDIENTE.value,
        referencia_id=referencia_id,
    )
    db.add(notificacion)
    if commit:
        db.commit()
        db.refresh(notificacion)
    return notificacion


def notificar_multicanal(
    db: Session,
    usuario_id: uuid.UUID,
    tipo: str,
    titulo: str,
    mensaje: str,
    referencia_id: uuid.UUID | None = None,
) -> dict:
    """Notifica al usuario por panel + correo + WhatsApp.

    Reglas (requerimiento 2026-11-27):
    - Siempre se registra la notificación en el panel.
    - Se envía correo al `correo_contacto` (o `email`).
    - Se envía WhatsApp SOLO si el usuario tiene `whatsapp` registrado.
    - El envío real lo despacha n8n (flujo 01); si no está configurado,
      la notificación queda solo en el panel.
    """
    from app.core.config import settings
    from app.models.usuario import Usuario

    usuario = db.get(Usuario, usuario_id)
    if usuario is None:
        return {"panel": False, "email": False, "whatsapp": False}

    notificacion = crear_notificacion(
        db,
        usuario_id=usuario_id,
        tipo=tipo,
        titulo=titulo,
        mensaje=mensaje,
        referencia_id=referencia_id,
        commit=True,
    )

    canales = {"panel": notificacion is not None, "email": False, "whatsapp": False}
    if not settings.n8n_webhook_comunicacion:
        return canales

    import httpx

    texto = f"{titulo}\n\n{mensaje}"

    def _despachar(canal: str, destino: str) -> bool:
        try:
            respuesta = httpx.post(
                settings.n8n_webhook_comunicacion,
                json={
                    "comunicacion_id": None,
                    "canal": canal,
                    "destino": destino,
                    "contenido": texto,
                    "empresa": None,
                    "contacto": usuario.nombre_completo,
                    "evento": "EXPOINCO 2027 · Notificación interna",
                },
                timeout=15.0,
            )
            respuesta.raise_for_status()
            return True
        except Exception:  # noqa: BLE001 - el panel ya quedó notificado
            return False

    correo = usuario.correo_contacto or usuario.email
    if correo:
        canales["email"] = _despachar("email", correo)
    if usuario.whatsapp:
        canales["whatsapp"] = _despachar("whatsapp", usuario.whatsapp)

    return canales


def listar_notificaciones(
    db: Session,
    usuario_id: uuid.UUID,
    solo_pendientes: bool = False,
    skip: int = 0,
    limit: int = 50,
) -> list[Notificacion]:
    """Lista las notificaciones de un usuario (más recientes primero)."""
    consulta = (
        select(Notificacion)
        .where(Notificacion.usuario_id == usuario_id)
        .order_by(Notificacion.created_at.desc())
    )
    if solo_pendientes:
        consulta = consulta.where(
            Notificacion.estado == EstadoNotificacion.PENDIENTE.value
        )
    consulta = consulta.offset(skip).limit(min(limit, 200))
    return list(db.scalars(consulta).all())


def marcar_leida(
    db: Session, notificacion: Notificacion, usuario_id: uuid.UUID
) -> Notificacion:
    """Marca una notificación como leída (solo su destinatario)."""
    if notificacion.usuario_id != usuario_id:
        raise PermissionError("La notificación no pertenece al usuario")
    notificacion.estado = EstadoNotificacion.LEIDO.value
    db.commit()
    db.refresh(notificacion)
    return notificacion
