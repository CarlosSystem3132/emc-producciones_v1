"""Módulo de IA: chat público, clasificación de leads y redacción asistida.

Todas las consultas pasan por el **router multi-proveedor** con fallback
automático por cuota diaria (`app.services.ia_router`). La IA es
asistida: sugiere y redacta, pero las decisiones críticas (cambios de
estado, campañas, contratos) las valida siempre un ser humano
(Decisión 4 de `docs/11`).
"""

import json
import re
import uuid

from fastapi import APIRouter, HTTPException, status

from app.api.deps import DbSession, UsuarioActual
from app.models.enums import EstadoLead, PrioridadLead, RolUsuario
from app.models.faq import Faq
from app.models.empresa import Contacto, Empresa
from app.models.lead import Lead
from app.schemas.ia import (
    ChatRequest,
    ChatResponse,
    ClasificacionSugerida,
    ClasificarLeadRequest,
    ProveedorEstadoOut,
    RedactarRequest,
    RedactarResponse,
)
from app.schemas.lead import LeadEstadoCambio, LeadUpdate
from app.services import base_conocimiento, faq_service, ia_router, lead_service
from app.services.ia_router import SinProveedoresIAError

router = APIRouter()


def _solo_gestion(usuario) -> None:
    if usuario.rol == RolUsuario.PRESIDENCIA.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Presidencia no usa las herramientas de IA",
        )


def _extraer_json(texto: str) -> dict:
    """Extrae el primer objeto JSON válido del texto del modelo."""
    limpio = re.sub(r"```(?:json)?", "", texto).strip()
    inicio = limpio.find("{")
    fin = limpio.rfind("}")
    if inicio == -1 or fin == -1:
        raise ValueError("El modelo no devolvió JSON")
    return json.loads(limpio[inicio : fin + 1])


def _error_ia(error: Exception) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail=str(error),
    )


# ---------------------------------------------------------------------------
# Chat público (chat flotante de la web)
# ---------------------------------------------------------------------------
@router.post(
    "/chat",
    response_model=ChatResponse,
    summary="Chat público del evento (IA)",
    description=(
        "Asistente de atención 24/7 (Agente 5). Responde consultas sobre el "
        "evento con la base de conocimiento oficial e invita a reservar stands."
    ),
)
def chat_publico(datos: ChatRequest, db: DbSession) -> ChatResponse:
    """Responde una consulta del chat flotante.

    Orden: 1) respuestas automáticas (FAQ del admin + disponibilidad real),
    2) IA multi-proveedor solo si no hay coincidencia.
    """
    ultima = datos.mensajes[-1].contenido

    # 1) Respuesta automática sin consumir IA.
    automatica = faq_service.buscar_respuesta(db, ultima)
    if automatica:
        return ChatResponse(
            respuesta=automatica,
            proveedor="respuesta_automatica",
            modelo="faq-admin",
        )

    # 2) IA multi-proveedor con fallback.
    historial = [
        {"role": "user" if m.rol == "usuario" else "assistant", "content": m.contenido}
        for m in datos.mensajes[-12:]
    ]
    try:
        resultado = ia_router.consultar(
            historial,
            sistema=base_conocimiento.SISTEMA_CHAT,
            max_tokens=500,
            temperatura=0.5,
        )
    except SinProveedoresIAError as error:
        raise _error_ia(error)

    return ChatResponse(
        respuesta=resultado["texto"],
        proveedor=resultado["proveedor"],
        modelo=resultado["modelo"],
    )


# ---------------------------------------------------------------------------
# Clasificación de leads
# ---------------------------------------------------------------------------
@router.post(
    "/clasificar-lead",
    response_model=ClasificacionSugerida,
    summary="Clasificación asistida de lead",
    description=(
        "Sugiere estado, prioridad y próxima acción a partir de las notas de "
        "seguimiento. Con `aplicar=true` se registra el cambio (validación "
        "humana: el usuario confirma al aplicar)."
    ),
)
def clasificar_lead(
    datos: ClasificarLeadRequest,
    usuario: UsuarioActual,
    db: DbSession,
) -> ClasificacionSugerida:
    """Clasifica un lead a partir de notas."""
    _solo_gestion(usuario)
    try:
        lead = lead_service.obtener_lead(db, datos.lead_id, usuario)
    except lead_service.LeadNoEncontradoError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))

    try:
        resultado = ia_router.consultar(
            [{"role": "user", "content": base_conocimiento.prompt_clasificacion(datos.notas)}],
            max_tokens=400,
            temperatura=0.2,
        )
        sugerencia = _extraer_json(resultado["texto"])
    except (SinProveedoresIAError, ValueError) as error:
        raise _error_ia(error)

    # Valida que los valores sugeridos sean estados/prioridades válidos.
    estado = str(sugerencia.get("estado_sugerido", "prospecto"))
    prioridad = str(sugerencia.get("prioridad_sugerida", "media"))
    try:
        estado_valido = EstadoLead(estado).value
    except ValueError:
        estado_valido = lead.estado
    try:
        prioridad_valida = PrioridadLead(prioridad).value
    except ValueError:
        prioridad_valida = lead.prioridad or "media"

    aplicado = False
    if datos.aplicar:
        lead_service.actualizar_lead(
            db,
            lead,
            LeadUpdate(
                prioridad=prioridad_valida,
                proxima_accion=sugerencia.get("proxima_accion"),
            ),
            usuario,
        )
        if estado_valido != lead.estado:
            lead_service.cambiar_estado(
                db,
                lead,
                LeadEstadoCambio(
                    estado=EstadoLead(estado_valido),
                    motivo=f"Clasificación IA: {sugerencia.get('justificacion', '')}",
                ),
                usuario,
            )
        aplicado = True

    return ClasificacionSugerida(
        estado_sugerido=estado_valido,
        prioridad_sugerida=prioridad_valida,
        proxima_accion=str(sugerencia.get("proxima_accion", "")),
        justificacion=str(sugerencia.get("justificacion", "")),
        aplicado=aplicado,
        proveedor=resultado["proveedor"],
    )


# ---------------------------------------------------------------------------
# Redacción asistida
# ---------------------------------------------------------------------------
@router.post(
    "/redactar",
    response_model=RedactarResponse,
    summary="Redacción asistida de comunicaciones",
    description=(
        "Redacta un borrador de comunicación para revisión humana. Para "
        "enviarla usa `/comunicaciones` con `contenido_override`."
    ),
)
def redactar(
    datos: RedactarRequest,
    usuario: UsuarioActual,
    db: DbSession,
) -> RedactarResponse:
    """Redacta un borrador de comunicación comercial."""
    _solo_gestion(usuario)

    empresa = db.get(Empresa, datos.empresa_id)
    if empresa is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Empresa no encontrada"
        )
    contacto = db.scalar(
        select_contacto(db, empresa.id)
    )

    try:
        resultado = ia_router.consultar(
            [
                {
                    "role": "user",
                    "content": base_conocimiento.prompt_redaccion(
                        datos.tipo,
                        datos.canal,
                        empresa.razon_social,
                        contacto.nombre if contacto else "Contacto general",
                        datos.contexto_extra or "",
                    ),
                }
            ],
            max_tokens=500,
            temperatura=0.7,
        )
    except SinProveedoresIAError as error:
        raise _error_ia(error)

    return RedactarResponse(
        contenido=resultado["texto"],
        proveedor=resultado["proveedor"],
        modelo=resultado["modelo"],
    )


def select_contacto(db: DbSession, empresa_id: uuid.UUID):
    """Consulta del primer contacto de la empresa."""
    from sqlalchemy import select

    return select(Contacto).where(Contacto.empresa_id == empresa_id).limit(1)


# ---------------------------------------------------------------------------
# Estado de los proveedores de IA
# ---------------------------------------------------------------------------
@router.get(
    "/proveedores",
    response_model=list[ProveedorEstadoOut],
    summary="Estado de los proveedores de IA (admin)",
    description=(
        "Muestra el consumo diario y disponibilidad de cada proveedor del "
        "router. Nunca expone las API keys."
    ),
)
def estado_proveedores(
    usuario: UsuarioActual, db: DbSession
) -> list[ProveedorEstadoOut]:
    """Estado de cuotas del router de IA."""
    if usuario.rol != RolUsuario.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo el administrador consulta el estado de la IA",
        )
    return [ProveedorEstadoOut(**ficha) for ficha in ia_router.estado_proveedores()]
