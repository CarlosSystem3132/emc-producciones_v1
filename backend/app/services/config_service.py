"""Configuración por acción (automático / con confirmación humana).

Cada acción configurable guarda su modo en la tabla `configuraciones`.
Los modos posibles son `automatico` y `confirmacion`.

Acciones configurables:
- `distribucion_empresas`  : reparto equitativo de empresas a ejecutivos.
- `envio_invitacion`       : envío de invitaciones.
- `envio_propuesta`        : envío de propuestas.
- `envio_contrato`         : envío de contratos.
- `envio_registro_web`     : comunicación de bienvenida al registrarse
                             una empresa desde el frontend.
- `estrategia_activa`      : id de la estrategia aprobada vigente.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.agente import Configuracion

# Claves válidas con su valor por defecto y descripción.
ACCIONES: dict[str, tuple[str, str]] = {
    "distribucion_empresas": (
        "automatico",
        "Distribución equitativa de empresas entre ejecutivos "
        "(automatico | confirmacion)",
    ),
    "envio_invitacion": (
        "confirmacion",
        "Envío de invitaciones (automatico | confirmacion)",
    ),
    "envio_propuesta": (
        "confirmacion",
        "Envío de propuestas (automatico | confirmacion)",
    ),
    "envio_contrato": (
        "confirmacion",
        "Envío de contratos (automatico | confirmacion)",
    ),
    "envio_registro_web": (
        "confirmacion",
        "Comunicación de bienvenida cuando una empresa se registra desde "
        "la web (automatico | confirmacion)",
    ),
    "estrategia_activa": (
        "",
        "ID de la estrategia aprobada que coordinan los agentes",
    ),
}


class ConfiguracionError(Exception):
    """Clave de configuración inválida."""


def _asegurar_defaults(db: Session) -> None:
    """Crea las configuraciones faltantes con sus valores por defecto."""
    existentes = set(db.scalars(select(Configuracion.clave)).all())
    for clave, (valor, descripcion) in ACCIONES.items():
        if clave not in existentes:
            db.add(Configuracion(clave=clave, valor=valor, descripcion=descripcion))
    db.commit()


def listar_configuraciones(db: Session) -> list[Configuracion]:
    """Lista todas las configuraciones (creando las que falten)."""
    _asegurar_defaults(db)
    return list(db.scalars(select(Configuracion).order_by(Configuracion.clave)).all())


def obtener_valor(db: Session, clave: str) -> str:
    """Devuelve el valor de una configuración (o su default)."""
    if clave not in ACCIONES:
        raise ConfiguracionError(f"Configuración desconocida: {clave}")
    fila = db.scalar(select(Configuracion).where(Configuracion.clave == clave))
    return fila.valor if fila else ACCIONES[clave][0]


def obtener_modo(db: Session, accion: str) -> str:
    """Devuelve el modo de una acción: `automatico` o `confirmacion`."""
    valor = obtener_valor(db, accion)
    return valor if valor in ("automatico", "confirmacion") else "confirmacion"


def actualizar_configuracion(db: Session, clave: str, valor: str) -> Configuracion:
    """Actualiza (o crea) una configuración."""
    if clave not in ACCIONES:
        raise ConfiguracionError(f"Configuración desconocida: {clave}")
    if clave != "estrategia_activa" and valor not in ("automatico", "confirmacion"):
        raise ConfiguracionError(
            "El valor debe ser 'automatico' o 'confirmacion'"
        )
    fila = db.scalar(select(Configuracion).where(Configuracion.clave == clave))
    if fila is None:
        fila = Configuracion(
            clave=clave, valor=valor, descripcion=ACCIONES[clave][1]
        )
        db.add(fila)
    else:
        fila.valor = valor
    db.commit()
    db.refresh(fila)
    return fila


def estrategia_activa_id(db: Session) -> uuid.UUID | None:
    """ID de la estrategia aprobada vigente (o None)."""
    valor = obtener_valor(db, "estrategia_activa")
    try:
        return uuid.UUID(valor) if valor else None
    except ValueError:
        return None


def fijar_estrategia_activa(db: Session, estrategia_id: uuid.UUID | None) -> None:
    """Registra la estrategia aprobada como vigente."""
    actualizar_configuracion(
        db, "estrategia_activa", str(estrategia_id) if estrategia_id else ""
    )
