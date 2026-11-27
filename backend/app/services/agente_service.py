"""Orquestador de los agentes de IA (flujo coordinado por estrategia).

Flujo (requerimiento 2026-11-27):

1. **Agente 1 — Estrategia**: el admin define objetivo, meta y reglas;
   el agente analiza y genera una PROPUESTA que el admin aprueba o
   rechaza. La estrategia aprobada es la que coordinan los demás agentes.
2. **Agente 2 — Prospección**: con la estrategia aprobada, busca empresas
   (web / redes / Google Maps vía proveedor de búsqueda), las registra y
   distribuye equitativamente entre ejecutivos (automático o con
   aprobación del admin, según configuración).
3. **Agente 3 — Difusión**: organiza los envíos (invitación, propuesta,
   contrato) con las plantillas; automático o con confirmación del
   ejecutivo (cola de aprobaciones).
4. **Agente 4 — Registro web**: procesa los registros y reservas del
   frontend, asigna ejecutivo equitativamente, notifica (panel + correo +
   WhatsApp) y dispara la comunicación inicial según configuración.

Cada agente tiene su configuración editable en el panel (objetivo, meta,
reglas, prompt y modo) en la tabla `agentes_ia`.
"""

import uuid
from datetime import datetime, timezone

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.agente import AgenteIA, AprobacionEnvio, Estrategia
from app.models.comunicacion import Comunicacion, Plantilla
from app.models.empresa import Contacto, Empresa
from app.models.enums import EstadoLead
from app.models.lead import Lead
from app.models.usuario import Usuario
from app.schemas.agente import (
    EnviosOrganizarResultado,
    EmpresaProspeccion,
    EstrategiaGenerar,
    ProspeccionResultado,
)
from app.schemas.comunicacion import ComunicacionEnviar
from app.services import (
    asignacion_service,
    config_service,
    empresa_service,
    ia_router,
    notificacion_service,
    plantilla_service,
    prospeccion_service,
)
from app.services.ia_router import SinProveedoresIAError
from app.services.prospeccion_service import SinProveedorBusquedaError


class AgenteError(Exception):
    """Error de ejecución de un agente."""


class EstrategiaNoEncontradaError(Exception):
    """La estrategia indicada no existe."""


def obtener_agente(db: Session, clave: str) -> AgenteIA | None:
    """Obtiene un agente por su clave (estrategia|prospeccion|difusion|registro)."""
    return db.scalar(select(AgenteIA).where(AgenteIA.clave == clave))


# ---------------------------------------------------------------------------
# Agente 1 — Estrategia
# ---------------------------------------------------------------------------
def _prompt_estrategia(agente: AgenteIA, objetivo: str, meta: str, reglas: str) -> str:
    return f"""Eres el Agente de Estrategia Comercial de EXPOINCO 2027 (Expo
Inmobiliaria y Construcción Internacional, 21-23 de abril de 2027, El Alto,
Bolivia; 52 stands de 9 m² a $us 98/m²; paquetes Oro $us 2.500, Platino
$us 4.500, Diamante $us 7.500; meta: 100% de ocupación antes de abril 2027).

CONFIGURACIÓN DEL ADMINISTRADOR:
- Objetivo: {objetivo}
- Meta: {meta}
- Reglas: {reglas}

{f"Instrucciones adicionales del agente: {agente.prompt_sistema}" if agente and agente.prompt_sistema else ""}

TAREA: analiza la situación y propón una estrategia comercial concreta.
Responde con texto plano en estas secciones:
1. DIAGNÓSTICO (breve)
2. SEGMENTOS PRIORITARIOS (qué rubros/empresas atacar primero)
3. TÁCTICAS DE PROSPECCIÓN (cómo encontrar las empresas)
4. SECUENCIA DE COMUNICACIÓN (invitación → propuesta → contrato)
5. CRONOGRAMA (hitos hasta abril 2027)
6. MÉTRICAS DE ÉXITO (cómo medir el avance)
7. RIESGOS Y MITIGACIÓN
Sé concreto y accionable. Máximo 500 palabras."""


def generar_propuesta_estrategia(
    db: Session, datos: EstrategiaGenerar, usuario: Usuario
) -> Estrategia:
    """Agente 1: analiza y genera una propuesta de estrategia.

    La propuesta queda en estado `propuesta` hasta que el administrador
    la apruebe (decisión humana obligatoria).
    """
    agente = obtener_agente(db, "estrategia")
    if agente is None or not agente.activo:
        raise AgenteError("El Agente de Estrategia no está activo")

    objetivo = datos.objetivo or agente.objetivo or ""
    meta = datos.meta or agente.meta or ""
    reglas = datos.reglas or agente.reglas or ""

    try:
        resultado = ia_router.consultar(
            [{"role": "user", "content": _prompt_estrategia(agente, objetivo, meta, reglas)}],
            max_tokens=1200,
            temperatura=0.6,
        )
    except SinProveedoresIAError as error:
        raise AgenteError(str(error))

    estrategia = Estrategia(
        agente_id=agente.id,
        objetivo=objetivo,
        meta=meta,
        reglas=reglas,
        propuesta=resultado["texto"],
        estado="propuesta",
    )
    db.add(estrategia)
    db.commit()
    db.refresh(estrategia)

    # Notifica a los administradores que hay una propuesta por revisar.
    for admin in db.scalars(
        select(Usuario).where(Usuario.rol == "admin", Usuario.estado == "activo")
    ).all():
        notificacion_service.crear_notificacion(
            db,
            usuario_id=admin.id,
            tipo="alerta",
            titulo="Propuesta de estrategia lista para revisión",
            mensaje="El Agente 1 generó una propuesta de estrategia. "
            "Revísala y apruébala desde el panel.",
            referencia_id=estrategia.id,
            commit=False,
        )
    db.commit()
    return estrategia


def aprobar_estrategia(
    db: Session, estrategia_id: uuid.UUID, usuario: Usuario, notas: str | None
) -> Estrategia:
    """Aprueba la estrategia: queda como vigente para los demás agentes."""
    estrategia = db.get(Estrategia, estrategia_id)
    if estrategia is None:
        raise EstrategiaNoEncontradaError("Estrategia no encontrada")
    if estrategia.estado != "propuesta":
        raise AgenteError(f"La estrategia ya fue resuelta ({estrategia.estado})")

    estrategia.estado = "aprobada"
    estrategia.aprobado_por = usuario.id
    estrategia.notas_admin = notas
    estrategia.fecha_aprobacion = datetime.now(timezone.utc)
    config_service.fijar_estrategia_activa(db, estrategia.id)
    db.commit()
    db.refresh(estrategia)
    return estrategia


def rechazar_estrategia(
    db: Session, estrategia_id: uuid.UUID, usuario: Usuario, notas: str | None
) -> Estrategia:
    """Rechaza la propuesta de estrategia."""
    estrategia = db.get(Estrategia, estrategia_id)
    if estrategia is None:
        raise EstrategiaNoEncontradaError("Estrategia no encontrada")
    if estrategia.estado != "propuesta":
        raise AgenteError(f"La estrategia ya fue resuelta ({estrategia.estado})")

    estrategia.estado = "rechazada"
    estrategia.aprobado_por = usuario.id
    estrategia.notas_admin = notas
    db.commit()
    db.refresh(estrategia)
    return estrategia


def contexto_estrategia(db: Session) -> str:
    """Texto de la estrategia aprobada vigente (para los demás agentes)."""
    estrategia_id = config_service.estrategia_activa_id(db)
    if not estrategia_id:
        return ""
    estrategia = db.get(Estrategia, estrategia_id)
    if estrategia is None:
        return ""
    return (
        f"ESTRATEGIA APROBADA (vigente):\n{estrategia.propuesta}\n"
        f"OBJETIVO: {estrategia.objetivo}\nMETA: {estrategia.meta or '—'}\n"
        f"REGLAS: {estrategia.reglas or '—'}"
    )


# ---------------------------------------------------------------------------
# Agente 2 — Prospección
# ---------------------------------------------------------------------------
def ejecutar_prospeccion(
    db: Session, consulta: str, cantidad: int, usuario: Usuario
) -> ProspeccionResultado:
    """Agente 2: busca empresas y las registra con distribución equitativa.

    - Con proveedor de búsqueda configurado: búsqueda automática.
    - Sin proveedor: devuelve el plan de búsqueda (modo asistido).
    """
    agente = obtener_agente(db, "prospeccion")
    if agente is None or not agente.activo:
        raise AgenteError("El Agente de Prospección no está activo")

    estrategia = contexto_estrategia(db)

    try:
        modo, encontradas = prospeccion_service.buscar_empresas(consulta, cantidad)
    except SinProveedorBusquedaError:
        # Modo asistido: la IA genera el plan de búsqueda.
        try:
            resultado = ia_router.consultar(
                [
                    {
                        "role": "user",
                        "content": (
                            f"{estrategia}\n\nEres el Agente de Prospección de "
                            "EXPOINCO 2027. Genera un PLAN DE BÚSQUEDA para "
                            f"encontrar empresas objetivo: «{consulta}».\n"
                            "Responde SOLO con una lista numerada de 6 a 10 "
                            "consultas de búsqueda (Google, directorios, "
                            "redes sociales, Google Maps) que un ejecutivo "
                            "puede usar manualmente."
                        ),
                    }
                ],
                max_tokens=500,
                temperatura=0.5,
            )
            plan = [
                linea.strip()
                for linea in resultado["texto"].splitlines()
                if linea.strip()
            ]
        except SinProveedoresIAError as error:
            raise AgenteError(str(error))

        return ProspeccionResultado(
            modo="asistido",
            mensaje=(
                "Sin proveedor de búsqueda configurado (SERPAPI_API_KEY, "
                "GOOGLE_PLACES_API_KEY o TAVILY_API_KEY). Usa este plan de "
                "búsqueda y registra los hallazgos con POST /empresas/importar."
            ),
            plan_busqueda=plan,
        )

    # Registro de las empresas encontradas.
    creadas: list[Empresa] = []
    duplicadas = 0
    errores = 0
    for hallazgo in encontradas:
        if not hallazgo.nombre:
            errores += 1
            continue
        duplicado = empresa_service.buscar_duplicado(
            db,
            razon_social=hallazgo.nombre,
            email=hallazgo.correo,
            whatsapp=hallazgo.whatsapp,
        )
        if duplicado:
            duplicadas += 1
            continue

        empresa = Empresa(
            razon_social=hallazgo.nombre,
            rubro=hallazgo.rubro,
            ciudad=hallazgo.ciudad,
            pais=hallazgo.pais,
            sitio_web=hallazgo.sitio_web,
            estado=EstadoLead.PROSPECTO.value,
            origen="prospeccion",
            creado_por=usuario.id,
        )
        db.add(empresa)
        db.flush()

        if hallazgo.correo or hallazgo.whatsapp or hallazgo.telefono:
            db.add(
                Contacto(
                    empresa_id=empresa.id,
                    nombre="Contacto por confirmar",
                    email=hallazgo.correo,
                    whatsapp=hallazgo.whatsapp,
                    telefono=hallazgo.telefono,
                )
            )
        db.add(
            Lead(
                empresa_id=empresa.id,
                origen="prospeccion",
                rubro=hallazgo.rubro,
                estado=EstadoLead.PROSPECTO.value,
            )
        )
        creadas.append(empresa)

    db.commit()

    # Distribución equitativa (automática o con aprobación del admin).
    modo_asignacion, reparto = asignacion_service.asignar_empresas(db, creadas)

    if modo_asignacion == "confirmacion" and creadas:
        propuesto = ", ".join(
            f"{item['ejecutivo']}: {item['cantidad']}" for item in reparto
        )
        for admin in db.scalars(
            select(Usuario).where(Usuario.rol == "admin", Usuario.estado == "activo")
        ).all():
            notificacion_service.crear_notificacion(
                db,
                usuario_id=admin.id,
                tipo="alerta",
                titulo=f"Prospección: {len(creadas)} empresas esperan reparto",
                mensaje=(
                    "Modo confirmación: revisa y asigna el reparto propuesto "
                    f"({propuesto}) desde el panel (Empresas → Editar ejecutivo)."
                ),
                commit=False,
            )
        db.commit()

    return ProspeccionResultado(
        modo=modo,
        mensaje=(
            f"Prospección completada con {prospeccion_service.proveedor_disponible()}: "
            f"{len(encontradas)} encontradas, {len(creadas)} registradas, "
            f"{duplicadas} duplicadas, {errores} incompletas. "
            f"Asignación: {modo_asignacion}."
        ),
        empresas_encontradas=len(encontradas),
        empresas_creadas=len(creadas),
        duplicadas=duplicadas,
        errores=errores,
        asignacion=reparto,
    )


# ---------------------------------------------------------------------------
# Agente 3 — Difusión (organización de envíos)
# ---------------------------------------------------------------------------
# Comunicación siguiente según el estado comercial de la empresa.
ESTADO_A_TIPO: dict[str, str] = {
    "prospecto": "invitacion",
    "contactado": "invitacion",
    "interesado": "propuesta",
    "propuesta_enviada": "propuesta",
    "en_negociacion": "contrato",
    "reserva_temporal": "contrato",
    "reservado": "contrato",
}


def _plantilla_para(
    db: Session, tipo: str, canal: str, ejecutivo_id: uuid.UUID | None
) -> Plantilla | None:
    """Elige la plantilla: prefiere la personal del ejecutivo, si no la global."""
    plantillas = plantilla_service.listar_plantillas(
        db, tipo=tipo, canal=canal, solo_activas=True
    )
    personales = [
        p for p in plantillas if p.ambito == "personal" and p.creado_por == ejecutivo_id
    ]
    if personales:
        return personales[0]
    globales = [p for p in plantillas if p.ambito == "global"]
    return globales[0] if globales else (plantillas[0] if plantillas else None)


def organizar_envios(
    db: Session, usuario: Usuario, empresa_id: uuid.UUID | None, canal: str
) -> EnviosOrganizarResultado:
    """Agente 3: organiza el envío correspondiente al estado de cada empresa.

    - Modo `automatico` (config `envio_<tipo>`): envía de inmediato.
    - Modo `confirmacion`: deja el mensaje en la cola de aprobación del
      ejecutivo (panel → Aprobaciones).
    """
    agente = obtener_agente(db, "difusion")
    if agente is None or not agente.activo:
        raise AgenteError("El Agente de Difusión no está activo")

    if empresa_id:
        empresas = [
            e
            for e in [db.get(Empresa, empresa_id)]
            if e is not None and e.activo
        ]
    else:
        empresas = list(
            db.scalars(
                select(Empresa)
                .where(
                    Empresa.activo.is_(True),
                    Empresa.estado.in_(list(ESTADO_A_TIPO.keys())),
                )
                .limit(100)
            ).all()
        )

    enviados = 0
    pendientes = 0
    omitidas = 0

    for empresa in empresas:
        tipo = ESTADO_A_TIPO.get(empresa.estado or "prospecto")
        if tipo is None:
            omitidas += 1
            continue

        ejecutivo_id = empresa.ejecutivo_id
        plantilla = _plantilla_para(db, tipo, canal, ejecutivo_id)
        if plantilla is None:
            omitidas += 1
            continue

        contacto = db.scalar(
            select(Contacto).where(Contacto.empresa_id == empresa.id).limit(1)
        )
        ejecutivo = db.get(Usuario, ejecutivo_id) if ejecutivo_id else usuario

        contexto = plantilla_service.construir_contexto(
            empresa=empresa, contacto=contacto, ejecutivo=ejecutivo
        )
        contenido = plantilla_service.renderizar(plantilla.contenido, contexto)

        modo = config_service.obtener_modo(db, f"envio_{tipo}")
        if modo == "automatico":
            try:
                from app.services import comunicacion_service

                comunicacion_service.enviar_comunicacion(
                    db,
                    ComunicacionEnviar(
                        plantilla_id=plantilla.id,
                        empresa_id=empresa.id,
                        contacto_id=contacto.id if contacto else None,
                        canal=canal,
                        contenido_override=contenido,
                    ),
                    usuario,
                )
                enviados += 1
            except Exception:  # noqa: BLE001 - frecuencia, destino, etc.
                omitidas += 1
        else:
            # Cola de confirmación del ejecutivo.
            aprobacion = AprobacionEnvio(
                empresa_id=empresa.id,
                plantilla_id=plantilla.id,
                tipo=tipo,
                canal=canal,
                contenido=contenido,
                estado="pendiente",
                ejecutivo_id=ejecutivo_id,
                creado_por=usuario.id,
            )
            db.add(aprobacion)
            pendientes += 1

            if ejecutivo_id:
                notificacion_service.crear_notificacion(
                    db,
                    usuario_id=ejecutivo_id,
                    tipo="seguimiento",
                    titulo=f"Envío por confirmar: {tipo} → {empresa.razon_social}",
                    mensaje="Revisa y aprueba el envío en tu panel (Aprobaciones).",
                    commit=False,
                )
    db.commit()

    return EnviosOrganizarResultado(
        procesadas=len(empresas),
        enviados=enviados,
        pendientes_aprobacion=pendientes,
        omitidas=omitidas,
        detalle=(
            f"{len(empresas)} empresas procesadas: {enviados} enviadas, "
            f"{pendientes} por confirmar del ejecutivo, {omitidas} omitidas."
        ),
    )


def resolver_aprobacion(
    db: Session, aprobacion: AprobacionEnvio, usuario: Usuario, aprobar: bool
) -> AprobacionEnvio:
    """El ejecutivo aprueba (se envía) o rechaza un envío pendiente."""
    if aprobacion.estado != "pendiente":
        raise AgenteError(f"La solicitud ya fue resuelta ({aprobacion.estado})")

    aprobacion.estado = "aprobado" if aprobar else "rechazado"
    aprobacion.resuelto_por = usuario.id
    aprobacion.fecha_resolucion = datetime.now(timezone.utc)

    if aprobar:
        from app.services import comunicacion_service

        comunicacion_service.enviar_comunicacion(
            db,
            ComunicacionEnviar(
                plantilla_id=aprobacion.plantilla_id,
                empresa_id=aprobacion.empresa_id,
                lead_id=aprobacion.lead_id,
                canal=aprobacion.canal,
                contenido_override=aprobacion.contenido,
            ),
            usuario,
        )

    db.commit()
    db.refresh(aprobacion)
    return aprobacion


# ---------------------------------------------------------------------------
# Agente 4 — Registro desde el frontend
# ---------------------------------------------------------------------------
def acciones_post_registro(
    db: Session,
    empresa: Empresa,
    contacto: Contacto | None,
    lead: Lead | None,
    notificar: bool = True,
) -> dict:
    """Agente 4: acciones tras registrar/reservar una empresa desde la web.

    1. Asignación equitativa del ejecutivo (si no tiene).
    2. Notificación al ejecutivo: panel + correo + WhatsApp (si tiene).
       Con `notificar=False` se omite (quien lo llamó ya notificó).
    3. Comunicación inicial a la empresa (automática o por confirmación
       según la configuración `envio_registro_web`).
    """
    agente = obtener_agente(db, "registro")
    resumen: dict = {"ejecutivo_id": None, "comunicacion": "ninguna"}

    if agente is None or not agente.activo:
        return resumen

    # 1) Asignación equitativa si la empresa no tiene ejecutivo.
    if empresa.ejecutivo_id is None:
        modo_asignacion, reparto = asignacion_service.asignar_empresas(db, [empresa])
        resumen["asignacion"] = {"modo": modo_asignacion, "reparto": reparto}
    db.commit()
    resumen["ejecutivo_id"] = str(empresa.ejecutivo_id) if empresa.ejecutivo_id else None

    # 2) Notificación al ejecutivo (panel + correo + WhatsApp).
    if empresa.ejecutivo_id and notificar:
        notificacion_service.notificar_multicanal(
            db,
            usuario_id=empresa.ejecutivo_id,
            tipo="lead",
            titulo=f"Nueva empresa registrada: {empresa.razon_social}",
            mensaje=(
                f"Origen: {empresa.origen}. "
                + (f"Contacto: {contacto.nombre} ({contacto.whatsapp or contacto.email or 'sin contacto'}). "
                   if contacto else "")
                + "Revísala en tu panel."
            ),
            referencia_id=empresa.id,
        )

    # 3) Comunicación inicial a la empresa (invitación de bienvenida).
    plantilla = _plantilla_para(db, "invitacion", "email", empresa.ejecutivo_id)
    if plantilla is None or contacto is None:
        return resumen

    contexto = plantilla_service.construir_contexto(
        empresa=empresa,
        contacto=contacto,
        ejecutivo=db.get(Usuario, empresa.ejecutivo_id) if empresa.ejecutivo_id else None,
    )
    contenido = plantilla_service.renderizar(plantilla.contenido, contexto)

    modo = config_service.obtener_modo(db, "envio_registro_web")
    if modo == "automatico":
        from app.services import comunicacion_service

        try:
            comunicacion_service.enviar_comunicacion(
                db,
                ComunicacionEnviar(
                    plantilla_id=plantilla.id,
                    empresa_id=empresa.id,
                    contacto_id=contacto.id,
                    canal="email",
                    contenido_override=contenido,
                ),
                db.get(Usuario, empresa.ejecutivo_id) if empresa.ejecutivo_id else None,
            )
            resumen["comunicacion"] = "enviada"
        except Exception:  # noqa: BLE001
            resumen["comunicacion"] = "error"
    else:
        aprobacion = AprobacionEnvio(
            empresa_id=empresa.id,
            lead_id=lead.id if lead else None,
            plantilla_id=plantilla.id,
            tipo="invitacion",
            canal="email",
            contenido=contenido,
            estado="pendiente",
            ejecutivo_id=empresa.ejecutivo_id,
        )
        db.add(aprobacion)
        db.commit()
        resumen["comunicacion"] = "pendiente_aprobacion"

    return resumen
