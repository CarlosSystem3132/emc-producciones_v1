"""Servicio de plantillas: CRUD y renderizado de variables.

Las plantillas usan variables con la sintaxis `{{variable}}`. El contexto
se construye desde la empresa, el contacto, el lead y el ejecutivo.
"""

import re
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.comunicacion import Plantilla
from app.models.empresa import Contacto, Empresa
from app.models.lead import Lead
from app.models.usuario import Usuario
from app.schemas.comunicacion import PlantillaCreate, PlantillaUpdate

# Variables soportadas (documentación para el usuario).
VARIABLES_DISPONIBLES = [
    "razon_social",
    "nombre_comercial",
    "rubro",
    "ciudad",
    "pais",
    "nombre_contacto",
    "cargo_contacto",
    "email_contacto",
    "whatsapp_contacto",
    "estado_lead",
    "ejecutivo_nombre",
    "ejecutivo_whatsapp",
    "ejecutivo_correo",
    "evento",
    "enlace_reserva",
]

PATRON_VARIABLE = re.compile(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}")

EVENTO = "Expo Inmobiliaria y Construcción EMC El Alto 2027"
ENLACE_RESERVA = "https://www.expoinmobiliariayconstruccion.com"


class PlantillaNoEncontradaError(Exception):
    """La plantilla indicada no existe."""


def crear_plantilla(
    db: Session,
    datos: PlantillaCreate,
    ambito: str = "global",
    creado_por: uuid.UUID | None = None,
) -> Plantilla:
    """Crea una plantilla de comunicación.

    `ambito`: `global` (admin) o `personal` (ejecutivo).
    """
    plantilla = Plantilla(
        **datos.model_dump(), ambito=ambito, creado_por=creado_por
    )
    db.add(plantilla)
    db.commit()
    db.refresh(plantilla)
    return plantilla


def listar_plantillas(
    db: Session,
    tipo: str | None = None,
    canal: str | None = None,
    solo_activas: bool = False,
) -> list[Plantilla]:
    """Lista plantillas con filtros."""
    consulta = select(Plantilla).order_by(Plantilla.nombre.asc())
    if tipo:
        consulta = consulta.where(Plantilla.tipo == tipo)
    if canal:
        consulta = consulta.where(Plantilla.canal == canal)
    if solo_activas:
        consulta = consulta.where(Plantilla.estado == "activa")
    return list(db.scalars(consulta).all())


def obtener_plantilla(db: Session, plantilla_id: uuid.UUID) -> Plantilla:
    """Obtiene una plantilla por id."""
    plantilla = db.get(Plantilla, plantilla_id)
    if plantilla is None:
        raise PlantillaNoEncontradaError("Plantilla no encontrada")
    return plantilla


def actualizar_plantilla(
    db: Session, plantilla: Plantilla, datos: PlantillaUpdate
) -> Plantilla:
    """Actualiza una plantilla."""
    for campo, valor in datos.model_dump(exclude_unset=True).items():
        setattr(plantilla, campo, valor)
    db.commit()
    db.refresh(plantilla)
    return plantilla


def eliminar_plantilla(db: Session, plantilla: Plantilla) -> None:
    """Elimina una plantilla."""
    db.delete(plantilla)
    db.commit()


# ---------------------------------------------------------------------------
# Renderizado
# ---------------------------------------------------------------------------
def construir_contexto(
    empresa: Empresa | None = None,
    contacto: Contacto | None = None,
    lead: Lead | None = None,
    ejecutivo: Usuario | None = None,
) -> dict[str, str]:
    """Construye el diccionario de variables para el renderizado."""
    contexto = {
        "evento": EVENTO,
        "enlace_reserva": ENLACE_RESERVA,
    }
    if empresa is not None:
        contexto.update(
            {
                "razon_social": empresa.razon_social or "",
                "nombre_comercial": empresa.nombre_comercial or "",
                "rubro": empresa.rubro or "",
                "ciudad": empresa.ciudad or "",
                "pais": empresa.pais or "",
            }
        )
    if contacto is not None:
        contexto.update(
            {
                "nombre_contacto": contacto.nombre or "",
                "cargo_contacto": contacto.cargo or "",
                "email_contacto": contacto.email or "",
                "whatsapp_contacto": contacto.whatsapp or "",
            }
        )
    if lead is not None:
        contexto["estado_lead"] = lead.estado or ""
    if ejecutivo is not None:
        contexto.update(
            {
                "ejecutivo_nombre": ejecutivo.nombre_completo or "",
                "ejecutivo_whatsapp": ejecutivo.whatsapp or "",
                "ejecutivo_correo": ejecutivo.correo_contacto or ejecutivo.email,
            }
        )
    return contexto


def renderizar(contenido: str, contexto: dict[str, str]) -> str:
    """Sustituye las variables `{{variable}}`. Las no definidas quedan vacías."""
    return PATRON_VARIABLE.sub(lambda m: contexto.get(m.group(1), ""), contenido)


def variables_detectadas(contenido: str) -> list[str]:
    """Devuelve las variables usadas en el contenido."""
    return sorted(set(PATRON_VARIABLE.findall(contenido)))
