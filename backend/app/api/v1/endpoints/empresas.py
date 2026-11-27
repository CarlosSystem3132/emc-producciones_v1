"""Empresas y contactos: CRM comercial con importación de base de clientes.

Reglas de visibilidad:
- admin / presidencia: todas las empresas (presidencia solo lectura).
- ejecutivo: solo sus empresas asignadas o registradas por él.
"""

import uuid

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile, status

from app.api.deps import DbSession, UsuarioActual
from app.models.enums import RolUsuario
from app.models.empresa import Empresa
from app.schemas.empresa import (
    ContactoCreate,
    ContactoOut,
    ContactoUpdate,
    EmpresaCreate,
    EmpresaDetalleOut,
    EmpresaOut,
    EmpresaUpdate,
    ImportacionResultado,
)
from app.services import empresa_service, importador
from app.services.empresa_service import (
    ContactoNoEncontradoError,
    DuplicadoError,
    EmpresaNoEncontradaError,
)

router = APIRouter()


@router.post(
    "/importar",
    response_model=ImportacionResultado,
    summary="Importar base de clientes (Excel o CSV)",
    description=(
        "Sube un archivo .xlsx o .csv con la base de clientes. El sistema "
        "detecta duplicados por razón social, correo y WhatsApp, crea la "
        "empresa + contacto + lead (estado `prospecto`) y asigna "
        "automáticamente al ejecutivo importador. Un ejecutivo solo puede "
        "importar a su propia cartera; el administrador puede indicar "
        "`ejecutivo_id`."
    ),
)
async def importar_base_clientes(
    usuario: UsuarioActual,
    db: DbSession,
    archivo: UploadFile = File(..., description="Archivo .xlsx o .csv"),
    ejecutivo_id: uuid.UUID | None = Form(
        default=None, description="Ejecutivo destino (solo administrador)"
    ),
) -> ImportacionResultado:
    """Importa una base de clientes desde un archivo."""
    if usuario.rol == RolUsuario.PRESIDENCIA.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Presidencia no registra empresas",
        )

    contenido = await archivo.read()
    try:
        filas = importador.leer_archivo(archivo.filename or "", contenido)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)
        )

    if not filas:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El archivo no contiene filas con datos",
        )

    return empresa_service.importar_filas(
        db,
        filas,
        usuario=usuario,
        nombre_archivo=archivo.filename or "archivo",
        ejecutivo_id=ejecutivo_id,
    )


@router.get(
    "/",
    response_model=list[EmpresaOut],
    summary="Listar empresas",
)
def listar_empresas(
    usuario: UsuarioActual,
    db: DbSession,
    q: str | None = Query(default=None, description="Búsqueda por razón social, nombre, rubro o ciudad"),
    estado: str | None = Query(default=None),
    rubro: str | None = Query(default=None),
    ejecutivo_id: uuid.UUID | None = Query(default=None, description="Filtro (admin/presidencia)"),
    incluir_inactivos: bool = Query(default=False),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[Empresa]:
    """Lista empresas según el rol del usuario."""
    return empresa_service.listar_empresas(
        db,
        usuario,
        q=q,
        estado=estado,
        rubro=rubro,
        ejecutivo_id=ejecutivo_id,
        incluir_inactivos=incluir_inactivos,
        skip=skip,
        limit=limit,
    )


@router.post(
    "/",
    response_model=EmpresaOut,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar empresa",
    description=(
        "Registra una empresa validando duplicados. Un ejecutivo queda "
        "asignado automáticamente; el administrador puede indicar "
        "`ejecutivo_id`."
    ),
)
def crear_empresa(
    datos: EmpresaCreate,
    usuario: UsuarioActual,
    db: DbSession,
) -> Empresa:
    """Registra una nueva empresa."""
    if usuario.rol == RolUsuario.PRESIDENCIA.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Presidencia no registra empresas",
        )
    try:
        return empresa_service.crear_empresa(db, datos, usuario)
    except DuplicadoError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))


@router.get(
    "/{empresa_id}/seguimiento",
    summary="Historial de seguimiento de la empresa",
    description=(
        "Línea de tiempo unificada: actividades, comunicaciones enviadas "
        "y envíos por confirmar, con su estado."
    ),
)
def historial_seguimiento(
    empresa_id: uuid.UUID,
    usuario: UsuarioActual,
    db: DbSession,
) -> list[dict]:
    """Devuelve el estado de seguimiento de una empresa."""
    try:
        empresa_service.obtener_empresa(db, empresa_id, usuario)
    except EmpresaNoEncontradaError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))

    from sqlalchemy import select

    from app.models.actividad import Actividad
    from app.models.agente import AprobacionEnvio
    from app.models.comunicacion import Comunicacion

    eventos: list[dict] = []

    for actividad in db.scalars(
        select(Actividad)
        .where(Actividad.empresa_id == empresa_id)
        .order_by(Actividad.created_at.desc())
        .limit(200)
    ).all():
        eventos.append(
            {
                "fecha": actividad.created_at.isoformat(),
                "tipo": f"actividad:{actividad.tipo}",
                "titulo": actividad.descripcion or actividad.tipo.replace("_", " "),
                "detalle": actividad.resultado,
                "estado": None,
            }
        )

    for comunicacion in db.scalars(
        select(Comunicacion)
        .where(Comunicacion.empresa_id == empresa_id)
        .order_by(Comunicacion.created_at.desc())
        .limit(200)
    ).all():
        eventos.append(
            {
                "fecha": comunicacion.created_at.isoformat(),
                "tipo": f"comunicacion:{comunicacion.canal}",
                "titulo": (comunicacion.contenido or "")[:80],
                "detalle": f"Plantilla: {comunicacion.plantilla_id or '—'}",
                "estado": comunicacion.estado,
            }
        )

    for aprobacion in db.scalars(
        select(AprobacionEnvio)
        .where(AprobacionEnvio.empresa_id == empresa_id)
        .order_by(AprobacionEnvio.created_at.desc())
        .limit(100)
    ).all():
        eventos.append(
            {
                "fecha": aprobacion.created_at.isoformat(),
                "tipo": f"envio:{aprobacion.tipo}",
                "titulo": f"{aprobacion.tipo.replace('_', ' ')} por {aprobacion.canal}",
                "detalle": aprobacion.contenido[:80],
                "estado": aprobacion.estado,
            }
        )

    eventos.sort(key=lambda e: e["fecha"], reverse=True)
    return eventos


@router.get(
    "/{empresa_id}",
    response_model=EmpresaDetalleOut,
    summary="Obtener empresa con contactos",
)
def obtener_empresa(
    empresa_id: uuid.UUID,
    usuario: UsuarioActual,
    db: DbSession,
) -> Empresa:
    """Obtiene una empresa con sus contactos."""
    try:
        return empresa_service.obtener_empresa(db, empresa_id, usuario)
    except EmpresaNoEncontradaError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


@router.patch(
    "/{empresa_id}",
    response_model=EmpresaOut,
    summary="Editar empresa",
)
def actualizar_empresa(
    empresa_id: uuid.UUID,
    datos: EmpresaUpdate,
    usuario: UsuarioActual,
    db: DbSession,
) -> Empresa:
    """Edita una empresa. Reasignar ejecutivo es solo del administrador."""
    try:
        empresa = empresa_service.obtener_empresa(db, empresa_id, usuario)
        return empresa_service.actualizar_empresa(db, empresa, datos, usuario)
    except EmpresaNoEncontradaError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    except DuplicadoError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(error))


@router.delete(
    "/{empresa_id}",
    summary="Desactivar empresa",
    description="Soft delete: la empresa y sus leads quedan inactivos.",
)
def desactivar_empresa(
    empresa_id: uuid.UUID,
    usuario: UsuarioActual,
    db: DbSession,
) -> dict:
    """Desactiva una empresa (no se elimina físicamente)."""
    try:
        empresa = empresa_service.obtener_empresa(db, empresa_id, usuario)
    except EmpresaNoEncontradaError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    empresa_service.desactivar_empresa(db, empresa)
    return {"mensaje": "Empresa desactivada", "empresa_id": str(empresa_id)}


# ---------------------------------------------------------------------------
# Contactos de la empresa
# ---------------------------------------------------------------------------
@router.get(
    "/{empresa_id}/contactos",
    response_model=list[ContactoOut],
    summary="Listar contactos de la empresa",
)
def listar_contactos(
    empresa_id: uuid.UUID,
    usuario: UsuarioActual,
    db: DbSession,
) -> list:
    """Lista los contactos de una empresa visible para el usuario."""
    try:
        empresa_service.obtener_empresa(db, empresa_id, usuario)
    except EmpresaNoEncontradaError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    return empresa_service.listar_contactos(db, empresa_id)


@router.post(
    "/{empresa_id}/contactos",
    response_model=ContactoOut,
    status_code=status.HTTP_201_CREATED,
    summary="Agregar contacto",
)
def crear_contacto(
    empresa_id: uuid.UUID,
    datos: ContactoCreate,
    usuario: UsuarioActual,
    db: DbSession,
):
    """Agrega un contacto a la empresa (valida duplicados)."""
    try:
        empresa = empresa_service.obtener_empresa(db, empresa_id, usuario)
        return empresa_service.crear_contacto(db, empresa, datos)
    except EmpresaNoEncontradaError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    except DuplicadoError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))


@router.patch(
    "/{empresa_id}/contactos/{contacto_id}",
    response_model=ContactoOut,
    summary="Editar contacto",
)
def actualizar_contacto(
    empresa_id: uuid.UUID,
    contacto_id: uuid.UUID,
    datos: ContactoUpdate,
    usuario: UsuarioActual,
    db: DbSession,
):
    """Edita un contacto de la empresa."""
    try:
        empresa_service.obtener_empresa(db, empresa_id, usuario)
        contacto = empresa_service.obtener_contacto(db, contacto_id)
        if contacto.empresa_id != empresa_id:
            raise ContactoNoEncontradoError("Contacto no encontrado")
        return empresa_service.actualizar_contacto(db, contacto, datos)
    except (EmpresaNoEncontradaError, ContactoNoEncontradoError) as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


@router.delete(
    "/{empresa_id}/contactos/{contacto_id}",
    summary="Desactivar contacto",
)
def desactivar_contacto(
    empresa_id: uuid.UUID,
    contacto_id: uuid.UUID,
    usuario: UsuarioActual,
    db: DbSession,
) -> dict:
    """Desactiva un contacto de la empresa."""
    try:
        empresa_service.obtener_empresa(db, empresa_id, usuario)
        contacto = empresa_service.obtener_contacto(db, contacto_id)
        if contacto.empresa_id != empresa_id:
            raise ContactoNoEncontradoError("Contacto no encontrado")
    except (EmpresaNoEncontradaError, ContactoNoEncontradoError) as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    empresa_service.desactivar_contacto(db, contacto)
    return {"mensaje": "Contacto desactivado", "contacto_id": str(contacto_id)}
