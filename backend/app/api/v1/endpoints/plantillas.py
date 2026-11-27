"""Plantillas de comunicación con variables `{{variable}}`."""

import uuid

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import DbSession, UsuarioActual
from app.models.comunicacion import Plantilla
from app.models.enums import RolUsuario
from app.schemas.comunicacion import (
    PlantillaCreate,
    PlantillaOut,
    PlantillaPreview,
    PlantillaRender,
    PlantillaUpdate,
)
from app.services import plantilla_service
from app.services.plantilla_service import PlantillaNoEncontradaError

router = APIRouter()


def _solo_admin(usuario) -> None:
    if usuario.rol != RolUsuario.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo el administrador gestiona las plantillas",
        )


def _validar_propiedad(usuario) -> None:
    """Solo admin y ejecutivos gestionan plantillas."""
    if usuario.rol == RolUsuario.PRESIDENCIA.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Presidencia no gestiona plantillas",
        )


def _es_propia_o_admin(usuario, plantilla) -> bool:
    """El usuario puede modificar la plantilla."""
    return usuario.rol == RolUsuario.ADMIN.value or (
        plantilla.ambito == "personal" and plantilla.creado_por == usuario.id
    )


@router.get(
    "/",
    response_model=list[PlantillaOut],
    summary="Listar plantillas",
    description=(
        "Variables disponibles: "
        + ", ".join(f"{{{{{v}}}}}" for v in plantilla_service.VARIABLES_DISPONIBLES)
    ),
)
def listar_plantillas(
    usuario: UsuarioActual,
    db: DbSession,
    tipo: str | None = Query(default=None),
    canal: str | None = Query(default=None),
    solo_activas: bool = Query(default=False),
) -> list[Plantilla]:
    """Lista las plantillas: el ejecutivo ve las globales y las suyas."""
    plantillas = plantilla_service.listar_plantillas(
        db, tipo=tipo, canal=canal, solo_activas=solo_activas
    )
    if usuario.rol == RolUsuario.EJECUTIVO.value:
        plantillas = [
            p
            for p in plantillas
            if p.ambito == "global" or p.creado_por == usuario.id
        ]
    return plantillas


@router.post(
    "/",
    response_model=PlantillaOut,
    status_code=status.HTTP_201_CREATED,
    summary="Crear plantilla (admin)",
)
def crear_plantilla(
    datos: PlantillaCreate, usuario: UsuarioActual, db: DbSession
) -> Plantilla:
    """Crea una plantilla con variables `{{variable}}`.

    El administrador crea plantillas `global` (uso de todos); el ejecutivo
    crea plantillas `personales` (uso propio).
    """
    if usuario.rol == RolUsuario.PRESIDENCIA.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Presidencia no gestiona plantillas",
        )
    ambito = "global" if usuario.rol == RolUsuario.ADMIN.value else "personal"
    return plantilla_service.crear_plantilla(
        db, datos, ambito=ambito, creado_por=usuario.id
    )


@router.get("/{plantilla_id}", response_model=PlantillaOut, summary="Obtener plantilla")
def obtener_plantilla(
    plantilla_id: uuid.UUID, usuario: UsuarioActual, db: DbSession
) -> Plantilla:
    """Obtiene una plantilla."""
    try:
        return plantilla_service.obtener_plantilla(db, plantilla_id)
    except PlantillaNoEncontradaError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


@router.patch(
    "/{plantilla_id}", response_model=PlantillaOut, summary="Editar plantilla (admin)"
)
def actualizar_plantilla(
    plantilla_id: uuid.UUID,
    datos: PlantillaUpdate,
    usuario: UsuarioActual,
    db: DbSession,
) -> Plantilla:
    """Edita una plantilla (admin: cualquiera; ejecutivo: solo la propia)."""
    _validar_propiedad(usuario)
    try:
        plantilla = plantilla_service.obtener_plantilla(db, plantilla_id)
        if not _es_propia_o_admin(usuario, plantilla):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo puedes editar tus propias plantillas",
            )
        return plantilla_service.actualizar_plantilla(db, plantilla, datos)
    except PlantillaNoEncontradaError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


@router.delete(
    "/{plantilla_id}", summary="Eliminar plantilla (admin)"
)
def eliminar_plantilla(
    plantilla_id: uuid.UUID, usuario: UsuarioActual, db: DbSession
) -> dict:
    """Elimina una plantilla (admin: cualquiera; ejecutivo: solo la propia)."""
    _validar_propiedad(usuario)
    try:
        plantilla = plantilla_service.obtener_plantilla(db, plantilla_id)
        if not _es_propia_o_admin(usuario, plantilla):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo puedes eliminar tus propias plantillas",
            )
        plantilla_service.eliminar_plantilla(db, plantilla)
    except PlantillaNoEncontradaError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    return {"mensaje": "Plantilla eliminada", "plantilla_id": str(plantilla_id)}


@router.post(
    "/preview",
    response_model=PlantillaRender,
    summary="Vista previa renderizada",
    description=(
        "Renderiza la plantilla con los datos de la empresa/lead indicados "
        "para revisión humana antes del envío."
    ),
)
def previsualizar(
    datos: PlantillaPreview, usuario: UsuarioActual, db: DbSession
) -> PlantillaRender:
    """Renderiza una plantilla con datos reales."""
    from app.models.empresa import Empresa
    from app.models.lead import Lead

    try:
        plantilla = plantilla_service.obtener_plantilla(db, datos.plantilla_id)
    except PlantillaNoEncontradaError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))

    empresa = db.get(Empresa, datos.empresa_id) if datos.empresa_id else None
    lead = db.get(Lead, datos.lead_id) if datos.lead_id else None
    contexto = plantilla_service.construir_contexto(
        empresa=empresa, lead=lead, ejecutivo=usuario
    )
    return PlantillaRender(
        contenido=plantilla_service.renderizar(plantilla.contenido, contexto),
        variables_detectadas=plantilla_service.variables_detectadas(plantilla.contenido),
    )
