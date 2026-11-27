"""Servicio de inventario: zonas, stands y paquetes.

Reglas (ver `docs/02` y `docs/04`):

- Solo el administrador gestiona el inventario.
- Un stand vendido no puede volver a estar disponible sin autorización.
- Un stand con reserva activa no puede eliminarse.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.actividad import Actividad
from app.models.enums import TipoActividad
from app.models.paquete import Paquete, paquete_stand
from app.models.reserva import Reserva
from app.models.stand import Stand, Zona
from app.schemas.inventario import (
    PaqueteCreate,
    PaqueteUpdate,
    StandCreate,
    StandUpdate,
    ZonaCreate,
    ZonaUpdate,
)


class ZonaNoEncontradaError(Exception):
    """La zona indicada no existe."""


class StandNoEncontradoError(Exception):
    """El stand indicado no existe."""


class PaqueteNoEncontradoError(Exception):
    """El paquete indicado no existe."""


class InventarioInvalidoError(Exception):
    """Operación inválida sobre el inventario."""


# ---------------------------------------------------------------------------
# Zonas
# ---------------------------------------------------------------------------
def crear_zona(db: Session, datos: ZonaCreate) -> Zona:
    """Crea una zona del recinto."""
    zona = Zona(**datos.model_dump())
    db.add(zona)
    db.commit()
    db.refresh(zona)
    return zona


def listar_zonas(db: Session) -> list[Zona]:
    """Lista las zonas del recinto."""
    return list(db.scalars(select(Zona).order_by(Zona.nombre.asc())).all())


def obtener_zona(db: Session, zona_id: uuid.UUID) -> Zona:
    """Obtiene una zona por id."""
    zona = db.get(Zona, zona_id)
    if zona is None:
        raise ZonaNoEncontradaError("Zona no encontrada")
    return zona


def actualizar_zona(db: Session, zona: Zona, datos: ZonaUpdate) -> Zona:
    """Actualiza una zona."""
    for campo, valor in datos.model_dump(exclude_unset=True).items():
        setattr(zona, campo, valor)
    db.commit()
    db.refresh(zona)
    return zona


def eliminar_zona(db: Session, zona: Zona) -> None:
    """Elimina una zona solo si no tiene stands."""
    tiene_stands = db.scalar(
        select(Stand.id).where(Stand.zona_id == zona.id).limit(1)
    )
    if tiene_stands:
        raise InventarioInvalidoError(
            "La zona tiene stands asociados: elimínalos o muévelos primero"
        )
    db.delete(zona)
    db.commit()


# ---------------------------------------------------------------------------
# Stands
# ---------------------------------------------------------------------------
def crear_stand(db: Session, datos: StandCreate) -> Stand:
    """Crea un stand, cancha o espacio exterior."""
    stand = Stand(**datos.model_dump())
    db.add(stand)
    db.commit()
    db.refresh(stand)
    return stand


def listar_stands(
    db: Session,
    zona_id: uuid.UUID | None = None,
    estado: str | None = None,
    tipo: str | None = None,
    busqueda: str | None = None,
    skip: int = 0,
    limit: int = 500,
) -> list[Stand]:
    """Lista stands con filtros."""
    consulta = select(Stand).order_by(Stand.codigo.asc())
    if zona_id:
        consulta = consulta.where(Stand.zona_id == zona_id)
    if estado:
        consulta = consulta.where(Stand.estado == estado)
    if tipo:
        consulta = consulta.where(Stand.tipo == tipo)
    if busqueda:
        consulta = consulta.where(Stand.codigo.ilike(f"%{busqueda}%"))
    consulta = consulta.offset(skip).limit(min(limit, 1000))
    return list(db.scalars(consulta).all())


def obtener_stand(db: Session, stand_id: uuid.UUID) -> Stand:
    """Obtiene un stand por id."""
    stand = db.get(Stand, stand_id)
    if stand is None:
        raise StandNoEncontradoError("Stand no encontrado")
    return stand


def actualizar_stand(db: Session, stand: Stand, datos: StandUpdate) -> Stand:
    """Actualiza un stand.

    Un stand vendido no puede volver a disponible sin autorización:
    el cambio por parte del administrador queda registrado en la
    auditoría (actividad `cambio_estado`).
    """
    cambios = datos.model_dump(exclude_unset=True)
    estado_anterior = stand.estado

    for campo, valor in cambios.items():
        setattr(stand, campo, valor)

    if (
        cambios.get("estado")
        and cambios["estado"] != estado_anterior
        and estado_anterior == "vendido"
    ):
        db.add(
            Actividad(
                tipo=TipoActividad.CAMBIO_ESTADO.value,
                descripcion=(
                    f"Autorización de cambio de estado del stand {stand.codigo}"
                ),
                resultado=f"{estado_anterior} -> {cambios['estado']}",
            )
        )

    db.commit()
    db.refresh(stand)
    return stand


def eliminar_stand(db: Session, stand: Stand) -> None:
    """Elimina un stand si no tiene reservas asociadas."""
    tiene_reservas = db.scalar(
        select(Reserva.id).where(Reserva.stand_id == stand.id).limit(1)
    )
    if tiene_reservas:
        raise InventarioInvalidoError(
            "El stand tiene reservas registradas: márcalo como "
            "'no_disponible' en lugar de eliminarlo"
        )
    if stand.estado not in ("disponible", "no_disponible"):
        raise InventarioInvalidoError(
            "Solo se pueden eliminar stands disponibles o no disponibles"
        )
    db.delete(stand)
    db.commit()


# ---------------------------------------------------------------------------
# Paquetes
# ---------------------------------------------------------------------------
def crear_paquete(db: Session, datos: PaqueteCreate) -> Paquete:
    """Crea un paquete comercial."""
    valores = datos.model_dump()
    paquete = Paquete(**valores)
    db.add(paquete)
    db.commit()
    db.refresh(paquete)
    return paquete


def listar_paquetes(db: Session, solo_activos: bool = False) -> list[Paquete]:
    """Lista los paquetes comerciales."""
    consulta = select(Paquete).order_by(Paquete.nombre.asc())
    if solo_activos:
        consulta = consulta.where(Paquete.estado == "activo")
    return list(
        db.scalars(consulta.options(selectinload(Paquete.stands))).all()
    )


def obtener_paquete(db: Session, paquete_id: uuid.UUID) -> Paquete:
    """Obtiene un paquete por id (con sus stands)."""
    paquete = db.scalar(
        select(Paquete)
        .options(selectinload(Paquete.stands))
        .where(Paquete.id == paquete_id)
    )
    if paquete is None:
        raise PaqueteNoEncontradoError("Paquete no encontrado")
    return paquete


def actualizar_paquete(
    db: Session, paquete: Paquete, datos: PaqueteUpdate
) -> Paquete:
    """Actualiza un paquete."""
    for campo, valor in datos.model_dump(exclude_unset=True).items():
        setattr(paquete, campo, valor)
    db.commit()
    db.refresh(paquete)
    return paquete


def eliminar_paquete(db: Session, paquete: Paquete) -> None:
    """Elimina un paquete (la asociación con stands se elimina en cascada)."""
    db.delete(paquete)
    db.commit()


def reemplazar_stands_paquete(
    db: Session, paquete: Paquete, stand_ids: list[uuid.UUID]
) -> Paquete:
    """Reemplaza la lista de stands asociados al paquete."""
    stands = list(db.scalars(select(Stand).where(Stand.id.in_(stand_ids))).all())
    if len(stands) != len(set(stand_ids)):
        raise StandNoEncontradoError("Algún stand indicado no existe")
    paquete.stands = stands
    db.commit()
    db.refresh(paquete)
    return paquete
