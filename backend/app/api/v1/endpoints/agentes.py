"""Agentes de IA: gestión, estrategia, prospección, envíos y configuración.

Flujo coordinado (requerimiento 2026-11-27):
- Agente 1 (estrategia): propone → admin aprueba → coordina a los demás.
- Agente 2 (prospección): busca empresas y las reparte equitativamente.
- Agente 3 (difusión): organiza envíos (auto o confirmación del ejecutivo).
- Agente 4 (registro web): registra, asigna, notifica y envía bienvenida.
"""

import uuid

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import DbSession, UsuarioActual
from app.models.agente import AgenteIA, AprobacionEnvio, Estrategia
from app.models.enums import RolUsuario
from app.schemas.agente import (
    AgenteOut,
    AgenteUpdate,
    AprobacionOut,
    ConfiguracionOut,
    ConfiguracionUpdate,
    EnviosOrganizarRequest,
    EnviosOrganizarResultado,
    EstrategiaGenerar,
    EstrategiaOut,
    EstrategiaResolver,
    ProspeccionRequest,
    ProspeccionResultado,
)
from app.services import agente_service, config_service
from app.services.agente_service import (
    AgenteError,
    EstrategiaNoEncontradaError,
)
from app.services.config_service import ConfiguracionError

router = APIRouter()


def _solo_admin(usuario) -> None:
    if usuario.rol != RolUsuario.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo el administrador gestiona los agentes de IA",
        )


# ---------------------------------------------------------------------------
# Agentes
# ---------------------------------------------------------------------------
@router.get("/agentes", response_model=list[AgenteOut], summary="Listar agentes de IA")
def listar_agentes(usuario: UsuarioActual, db: DbSession) -> list[AgenteIA]:
    """Lista los agentes configurables (objetivo, meta, reglas, prompt, modo)."""
    from sqlalchemy import select

    return list(db.scalars(select(AgenteIA).order_by(AgenteIA.clave)).all())


@router.patch(
    "/agentes/{agente_id}",
    response_model=AgenteOut,
    summary="Editar agente de IA (admin)",
    description=(
        "Edita objetivo, meta, reglas, prompt del sistema y modo de "
        "operación (`automatico` o `confirmacion`)."
    ),
)
def actualizar_agente(
    agente_id: uuid.UUID,
    datos: AgenteUpdate,
    usuario: UsuarioActual,
    db: DbSession,
) -> AgenteIA:
    """Edita la configuración de un agente."""
    _solo_admin(usuario)
    agente = db.get(AgenteIA, agente_id)
    if agente is None:
        raise HTTPException(status_code=404, detail="Agente no encontrado")
    for campo, valor in datos.model_dump(exclude_unset=True).items():
        setattr(agente, campo, valor)
    db.commit()
    db.refresh(agente)
    return agente


# ---------------------------------------------------------------------------
# Estrategia (Agente 1)
# ---------------------------------------------------------------------------
@router.post(
    "/estrategia/generar",
    response_model=EstrategiaOut,
    status_code=status.HTTP_201_CREATED,
    summary="Generar propuesta de estrategia (Agente 1)",
    description=(
        "El agente analiza el objetivo, la meta y las reglas, y genera una "
        "propuesta que queda pendiente de aprobación del administrador."
    ),
)
def generar_estrategia(
    datos: EstrategiaGenerar, usuario: UsuarioActual, db: DbSession
) -> Estrategia:
    """Genera una propuesta estratégica (pendiente de aprobación)."""
    _solo_admin(usuario)
    try:
        return agente_service.generar_propuesta_estrategia(db, datos, usuario)
    except AgenteError as error:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(error))


@router.get(
    "/estrategias",
    response_model=list[EstrategiaOut],
    summary="Listar estrategias",
)
def listar_estrategias(
    usuario: UsuarioActual,
    db: DbSession,
    estado: str | None = Query(default=None),
) -> list[Estrategia]:
    """Lista las propuestas de estrategia."""
    from sqlalchemy import select

    consulta = select(Estrategia).order_by(Estrategia.created_at.desc())
    if estado:
        consulta = consulta.where(Estrategia.estado == estado)
    return list(db.scalars(consulta).all())


@router.post(
    "/estrategias/{estrategia_id}/aprobar",
    response_model=EstrategiaOut,
    summary="Aprobar estrategia (decisión humana)",
    description="Aprueba la propuesta y la fija como estrategia vigente.",
)
def aprobar_estrategia(
    estrategia_id: uuid.UUID,
    datos: EstrategiaResolver,
    usuario: UsuarioActual,
    db: DbSession,
) -> Estrategia:
    """Aprueba una estrategia."""
    _solo_admin(usuario)
    try:
        return agente_service.aprobar_estrategia(
            db, estrategia_id, usuario, datos.notas_admin
        )
    except EstrategiaNoEncontradaError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except AgenteError as error:
        raise HTTPException(status_code=409, detail=str(error))


@router.post(
    "/estrategias/{estrategia_id}/rechazar",
    response_model=EstrategiaOut,
    summary="Rechazar estrategia",
)
def rechazar_estrategia(
    estrategia_id: uuid.UUID,
    datos: EstrategiaResolver,
    usuario: UsuarioActual,
    db: DbSession,
) -> Estrategia:
    """Rechaza una propuesta de estrategia."""
    _solo_admin(usuario)
    try:
        return agente_service.rechazar_estrategia(
            db, estrategia_id, usuario, datos.notas_admin
        )
    except EstrategiaNoEncontradaError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except AgenteError as error:
        raise HTTPException(status_code=409, detail=str(error))


# ---------------------------------------------------------------------------
# Prospección (Agente 2)
# ---------------------------------------------------------------------------
@router.post(
    "/prospeccion/ejecutar",
    response_model=ProspeccionResultado,
    summary="Ejecutar prospección de empresas (Agente 2)",
    description=(
        "Busca empresas objetivo (web, redes, Google Maps) con la "
        "estrategia aprobada, las registra y las reparte equitativamente. "
        "Sin proveedor de búsqueda configurado devuelve el plan de "
        "búsqueda (modo asistido)."
    ),
)
def ejecutar_prospeccion(
    datos: ProspeccionRequest, usuario: UsuarioActual, db: DbSession
) -> ProspeccionResultado:
    """Ejecuta una ronda de prospección."""
    _solo_admin(usuario)
    try:
        return agente_service.ejecutar_prospeccion(
            db, datos.consulta, datos.cantidad, usuario
        )
    except AgenteError as error:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(error))


# ---------------------------------------------------------------------------
# Envíos (Agente 3) y cola de aprobaciones del ejecutivo
# ---------------------------------------------------------------------------
@router.post(
    "/envios/organizar",
    response_model=EnviosOrganizarResultado,
    summary="Organizar envíos según el estado de las empresas (Agente 3)",
    description=(
        "Procesa las empresas y organiza la comunicación correspondiente "
        "(invitación/propuesta/contrato): envío automático o cola de "
        "confirmación del ejecutivo, según la configuración por acción."
    ),
)
def organizar_envios(
    datos: EnviosOrganizarRequest, usuario: UsuarioActual, db: DbSession
) -> EnviosOrganizarResultado:
    """Organiza los envíos del Agente 3."""
    if usuario.rol == RolUsuario.PRESIDENCIA.value:
        raise HTTPException(status_code=403, detail="Presidencia no organiza envíos")
    try:
        return agente_service.organizar_envios(
            db, usuario, datos.empresa_id, datos.canal
        )
    except AgenteError as error:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(error))


@router.get(
    "/envios/aprobaciones",
    response_model=list[AprobacionOut],
    summary="Cola de aprobaciones de envío",
    description=(
        "El ejecutivo ve sus envíos pendientes de confirmación; el "
        "administrador ve todos."
    ),
)
def listar_aprobaciones(
    usuario: UsuarioActual,
    db: DbSession,
    estado: str | None = Query(default="pendiente"),
) -> list[AprobacionEnvio]:
    """Lista los envíos por confirmar."""
    from sqlalchemy import select

    consulta = select(AprobacionEnvio).order_by(AprobacionEnvio.created_at.desc())
    if estado:
        consulta = consulta.where(AprobacionEnvio.estado == estado)
    if usuario.rol != RolUsuario.ADMIN.value:
        consulta = consulta.where(AprobacionEnvio.ejecutivo_id == usuario.id)
    return list(db.scalars(consulta.limit(200)).all())


@router.post(
    "/envios/aprobaciones/{aprobacion_id}/aprobar",
    response_model=AprobacionOut,
    summary="Aprobar envío (lo envía)",
)
def aprobar_envio(
    aprobacion_id: uuid.UUID, usuario: UsuarioActual, db: DbSession
) -> AprobacionEnvio:
    """Aprueba un envío pendiente: se envía de inmediato."""
    return _resolver_aprobacion(db, aprobacion_id, usuario, aprobar=True)


@router.post(
    "/envios/aprobaciones/{aprobacion_id}/rechazar",
    response_model=AprobacionOut,
    summary="Rechazar envío",
)
def rechazar_envio(
    aprobacion_id: uuid.UUID, usuario: UsuarioActual, db: DbSession
) -> AprobacionEnvio:
    """Rechaza un envío pendiente."""
    return _resolver_aprobacion(db, aprobacion_id, usuario, aprobar=False)


def _resolver_aprobacion(
    db: DbSession, aprobacion_id: uuid.UUID, usuario, aprobar: bool
) -> AprobacionEnvio:
    aprobacion = db.get(AprobacionEnvio, aprobacion_id)
    if aprobacion is None:
        raise HTTPException(status_code=404, detail="Solicitud no encontrada")
    if usuario.rol != RolUsuario.ADMIN.value and aprobacion.ejecutivo_id != usuario.id:
        raise HTTPException(status_code=404, detail="Solicitud no encontrada")
    try:
        return agente_service.resolver_aprobacion(db, aprobacion, usuario, aprobar)
    except AgenteError as error:
        raise HTTPException(status_code=409, detail=str(error))


# ---------------------------------------------------------------------------
# Configuraciones (modos por acción)
# ---------------------------------------------------------------------------
@router.get(
    "/configuraciones",
    response_model=list[ConfiguracionOut],
    summary="Configuraciones por acción (admin)",
    description=(
        "Modo de cada acción configurable: `automatico` o `confirmacion`."
    ),
)
def listar_configuraciones(
    usuario: UsuarioActual, db: DbSession
) -> list[ConfiguracionOut]:
    """Lista las configuraciones del sistema."""
    _solo_admin(usuario)
    return [ConfiguracionOut(**c.__dict__) for c in config_service.listar_configuraciones(db)]


@router.put(
    "/configuraciones/{clave}",
    response_model=ConfiguracionOut,
    summary="Actualizar configuración (admin)",
)
def actualizar_configuracion(
    clave: str,
    datos: ConfiguracionUpdate,
    usuario: UsuarioActual,
    db: DbSession,
) -> ConfiguracionOut:
    """Actualiza el modo de una acción."""
    _solo_admin(usuario)
    try:
        fila = config_service.actualizar_configuracion(db, clave, datos.valor)
    except ConfiguracionError as error:
        raise HTTPException(status_code=400, detail=str(error))
    return ConfiguracionOut(clave=fila.clave, valor=fila.valor, descripcion=fila.descripcion)
