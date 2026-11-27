"""Distribución equitativa de empresas entre ejecutivos de ventas.

Regla (requerimiento 2026-11-27): los registros se reparten de manera
equitativa entre todos los ejecutivos activos (ej: 6 empresas y 3
ejecutivos → 2 a cada uno). La asignación puede ser automática o
requerir aprobación del administrador según la configuración
`distribucion_empresas`.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.empresa import Empresa
from app.models.enums import EstadoUsuario, RolUsuario
from app.models.usuario import Usuario
from app.services import config_service


def ejecutivos_activos(db: Session) -> list[Usuario]:
    """Ejecutivos de ventas activos."""
    return list(
        db.scalars(
            select(Usuario)
            .where(
                Usuario.rol == RolUsuario.EJECUTIVO.value,
                Usuario.estado == EstadoUsuario.ACTIVO.value,
            )
            .order_by(Usuario.created_at.asc())
        ).all()
    )


def _carga(ejecutivo: Usuario) -> int:
    """Cantidad de empresas asignadas al ejecutivo."""
    return len(ejecutivo.empresas_asignadas)


def siguiente_ejecutivo(db: Session, ultimo_id: str | None = None) -> Usuario | None:
    """Ejecutivo con menor carga (desempate estable por orden de creación).

    `ultimo_id` permite rotar el desempate para repartos realmente
    equitativos cuando hay empate de carga.
    """
    ejecutivos = ejecutivos_activos(db)
    if not ejecutivos:
        return None

    min_carga = min(_carga(e) for e in ejecutivos)
    candidatos = [e for e in ejecutivos if _carga(e) == min_carga]

    if ultimo_id:
        ids = [str(e.id) for e in candidatos]
        if str(ultimo_id) in ids:
            indice = (ids.index(str(ultimo_id)) + 1) % len(candidatos)
            return candidatos[indice]
    return candidatos[0]


def reparto_propuesto(db: Session, cantidad: int) -> list[dict]:
    """Propuesta de reparto equitativo sin aplicar (para aprobación).

    Devuelve [{"ejecutivo_id", "ejecutivo", "cantidad"}] con el reparto
    redondo (ej: 6 empresas / 3 ejecutivos = 2 c/u).
    """
    ejecutivos = ejecutivos_activos(db)
    if not ejecutivos or cantidad <= 0:
        return []

    base = cantidad // len(ejecutivos)
    resto = cantidad % len(ejecutivos)
    propuesta = []
    for indice, ejecutivo in enumerate(ejecutivos):
        propuesta.append(
            {
                "ejecutivo_id": str(ejecutivo.id),
                "ejecutivo": ejecutivo.nombre_completo,
                "cantidad": base + (1 if indice < resto else 0),
            }
        )
    return propuesta


def asignar_empresa(db: Session, empresa: Empresa, ultimo_id: str | None = None) -> Usuario | None:
    """Asigna una empresa al siguiente ejecutivo de la ronda equitativa."""
    ejecutivo = siguiente_ejecutivo(db, ultimo_id=ultimo_id)
    if ejecutivo is not None:
        empresa.ejecutivo_id = ejecutivo.id
    return ejecutivo


def asignar_empresas(
    db: Session, empresas: list[Empresa]
) -> tuple[str, list[dict]]:
    """Asigna un lote de empresas según la configuración.

    - Modo `automatico`: asigna de forma equitativa y confirma.
    - Modo `confirmacion`: NO asigna; devuelve el reparto propuesto para
      que el administrador lo apruebe desde su panel (notificación).

    Devuelve (modo_aplicado, reparto).
    """
    modo = config_service.obtener_modo(db, "distribucion_empresas")

    if modo == "confirmacion":
        propuesta = reparto_propuesto(db, len(empresas))
        return "confirmacion", propuesta

    ultimo_id: str | None = None
    conteo: dict[str, int] = {}
    for empresa in empresas:
        ejecutivo = asignar_empresa(db, empresa, ultimo_id=ultimo_id)
        if ejecutivo is not None:
            ultimo_id = str(ejecutivo.id)
            conteo[ejecutivo.nombre_completo] = (
                conteo.get(ejecutivo.nombre_completo, 0) + 1
            )
    db.commit()

    reparto = [
        {"ejecutivo": nombre, "cantidad": cantidad}
        for nombre, cantidad in conteo.items()
    ]
    return "automatico", reparto
