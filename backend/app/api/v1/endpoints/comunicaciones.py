"""Comunicaciones: envíos, registro, propuestas PDF y callback de n8n."""

import uuid

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from fastapi.responses import FileResponse

from app.api.deps import DbSession, UsuarioActual
from app.core.config import settings
from app.models.comunicacion import Comunicacion
from app.models.documento import Documento
from app.models.enums import RolUsuario
from app.schemas.comunicacion import (
    ComunicacionCallback,
    ComunicacionEnviar,
    ComunicacionOut,
    DocumentoOut,
    PropuestaRequest,
)
from app.services import comunicacion_service
from app.services.comunicacion_service import (
    ComunicacionInvalidaError,
    DestinoError,
    DocumentoNoEncontradoError,
    FrecuenciaError,
)
from app.services.plantilla_service import PlantillaNoEncontradaError

router = APIRouter()


def _solo_gestion(usuario) -> None:
    """Solo admin y ejecutivos registran comunicaciones."""
    if usuario.rol == RolUsuario.PRESIDENCIA.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Presidencia no registra comunicaciones",
        )


@router.get(
    "/",
    response_model=list[ComunicacionOut],
    summary="Registro de comunicaciones",
)
def listar_comunicaciones(
    usuario: UsuarioActual,
    db: DbSession,
    empresa_id: uuid.UUID | None = Query(default=None),
    lead_id: uuid.UUID | None = Query(default=None),
    canal: str | None = Query(default=None),
    estado: str | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[Comunicacion]:
    """Lista las comunicaciones registradas."""
    return comunicacion_service.listar_comunicaciones(
        db,
        empresa_id=empresa_id,
        lead_id=lead_id,
        canal=canal,
        estado=estado,
        skip=skip,
        limit=limit,
    )


@router.post(
    "/",
    response_model=ComunicacionOut,
    status_code=status.HTTP_201_CREATED,
    summary="Enviar comunicación",
    description=(
        "Renderiza la plantilla, aplica el control de frecuencia y despacha "
        "el mensaje por n8n (Gmail / WhatsApp Cloud API). Requiere revisión "
        "humana previa: usa `contenido_override` para ajustar el texto."
    ),
)
def enviar_comunicacion(
    datos: ComunicacionEnviar,
    usuario: UsuarioActual,
    db: DbSession,
) -> Comunicacion:
    """Envía una comunicación a una empresa."""
    _solo_gestion(usuario)
    try:
        return comunicacion_service.enviar_comunicacion(db, datos, usuario)
    except (ComunicacionInvalidaError, PlantillaNoEncontradaError) as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))
    except FrecuenciaError as error:
        raise HTTPException(status_code=status.HTTP_429_CONFLICT, detail=str(error))
    except DestinoError as error:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(error))


@router.post(
    "/callback",
    response_model=ComunicacionOut,
    summary="Callback de n8n (estado de entrega)",
    description=(
        "n8n actualiza el estado de la comunicación (entregado, leído, "
        "respondido, error). Protegido con el header `X-Emc-Token` si "
        "CALLBACK_TOKEN está configurado."
    ),
)
def callback_comunicacion(
    datos: ComunicacionCallback,
    db: DbSession,
    x_emc_token: str | None = Header(default=None),
) -> Comunicacion:
    """Actualiza el estado de una comunicación desde n8n."""
    if settings.callback_token and x_emc_token != settings.callback_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Token inválido"
        )
    try:
        return comunicacion_service.actualizar_estado_comunicacion(db, datos)
    except ComunicacionInvalidaError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


# ---------------------------------------------------------------------------
# Propuestas PDF
# ---------------------------------------------------------------------------
@router.post(
    "/propuestas",
    response_model=DocumentoOut,
    status_code=status.HTTP_201_CREATED,
    summary="Generar propuesta comercial (PDF)",
    description=(
        "Genera una propuesta personalizada en PDF (empresa, stand, paquete, "
        "precio y ejecutivo) y la registra como documento."
    ),
)
def generar_propuesta(
    datos: PropuestaRequest,
    usuario: UsuarioActual,
    db: DbSession,
) -> Documento:
    """Genera una propuesta PDF."""
    _solo_gestion(usuario)
    try:
        return comunicacion_service.generar_propuesta_pdf(db, datos, usuario)
    except ComunicacionInvalidaError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.get(
    "/documentos",
    response_model=list[DocumentoOut],
    summary="Listar documentos generados",
)
def listar_documentos(
    usuario: UsuarioActual,
    db: DbSession,
    empresa_id: uuid.UUID | None = Query(default=None),
    lead_id: uuid.UUID | None = Query(default=None),
) -> list[Documento]:
    """Lista propuestas, contratos y comprobantes generados."""
    return comunicacion_service.listar_documentos(
        db, empresa_id=empresa_id, lead_id=lead_id
    )


@router.get(
    "/documentos/{documento_id}/descargar",
    summary="Descargar documento (PDF)",
    response_class=FileResponse,
)
def descargar_documento(
    documento_id: uuid.UUID,
    usuario: UsuarioActual,
    db: DbSession,
):
    """Descarga el archivo de un documento generado."""
    documento = db.get(Documento, documento_id)
    if documento is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Documento no encontrado"
        )
    try:
        ruta = comunicacion_service.ruta_documento(documento)
    except DocumentoNoEncontradoError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    return FileResponse(ruta, filename=documento.nombre, media_type="application/pdf")
