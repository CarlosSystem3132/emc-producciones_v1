"""Preguntas frecuentes del chat (gestionadas por el administrador)."""

import uuid

from fastapi import APIRouter, HTTPException, status

from app.api.deps import DbSession, UsuarioActual
from app.models.enums import RolUsuario
from app.models.faq import Faq
from app.schemas.faq import FaqCreate, FaqOut, FaqUpdate
from app.services import faq_service

router = APIRouter()


def _solo_admin(usuario) -> None:
    if usuario.rol != RolUsuario.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo el administrador gestiona las preguntas frecuentes",
        )


@router.get(
    "/",
    response_model=list[FaqOut],
    summary="Listar preguntas frecuentes",
    description=(
        "El chat público responde automáticamente con estas entradas sin "
        "consumir consultas de IA. El admin las gestiona desde el panel."
    ),
)
def listar_faqs(
    usuario: UsuarioActual,
    db: DbSession,
    solo_activas: bool = False,
) -> list[Faq]:
    """Lista las preguntas frecuentes."""
    return faq_service.listar_faqs(db, solo_activas=solo_activas)


@router.post(
    "/",
    response_model=FaqOut,
    status_code=status.HTTP_201_CREATED,
    summary="Crear pregunta frecuente (admin)",
)
def crear_faq(
    datos: FaqCreate, usuario: UsuarioActual, db: DbSession
) -> Faq:
    """Crea una respuesta automática para el chat."""
    _solo_admin(usuario)
    return faq_service.crear_faq(
        db, datos.pregunta, datos.respuesta, datos.palabras_clave
    )


@router.patch(
    "/{faq_id}",
    response_model=FaqOut,
    summary="Editar pregunta frecuente (admin)",
)
def actualizar_faq(
    faq_id: uuid.UUID,
    datos: FaqUpdate,
    usuario: UsuarioActual,
    db: DbSession,
) -> Faq:
    """Edita una pregunta frecuente."""
    _solo_admin(usuario)
    faq = db.get(Faq, faq_id)
    if faq is None:
        raise HTTPException(status_code=404, detail="Pregunta no encontrada")
    return faq_service.actualizar_faq(
        db, faq, datos.model_dump(exclude_unset=True)
    )


@router.delete(
    "/{faq_id}",
    summary="Eliminar pregunta frecuente (admin)",
)
def eliminar_faq(
    faq_id: uuid.UUID, usuario: UsuarioActual, db: DbSession
) -> dict:
    """Elimina una pregunta frecuente."""
    _solo_admin(usuario)
    faq = db.get(Faq, faq_id)
    if faq is None:
        raise HTTPException(status_code=404, detail="Pregunta no encontrada")
    faq_service.eliminar_faq(db, faq)
    return {"mensaje": "Pregunta eliminada", "faq_id": str(faq_id)}
