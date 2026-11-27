"""Modelos ORM del sistema.

Importar todos los modelos aquí permite que Alembic detecte el metadata
completo para las migraciones autogeneradas.
"""

from app.core.database import Base
from app.models.actividad import Actividad
from app.models.agente import AgenteIA, AprobacionEnvio, Configuracion, Estrategia
from app.models.base import CreatedAtMixin, TimestampsMixin, UUIDPrimaryKeyMixin
from app.models.comunicacion import Campana, Comunicacion, Plantilla
from app.models.documento import Documento
from app.models.empresa import Contacto, Empresa
from app.models.enums import (
    EstadoCampana,
    EstadoComunicacion,
    EstadoLead,
    EstadoNotificacion,
    EstadoPlantilla,
    EstadoReserva,
    EstadoStand,
    EstadoUsuario,
    PrioridadLead,
    RolUsuario,
    TipoStand,
    TipoZona,
)
from app.models.faq import Faq
from app.models.lead import Lead
from app.models.notificacion import Notificacion
from app.models.paquete import Paquete, paquete_stand
from app.models.reserva import Reserva
from app.models.stand import Stand, Zona
from app.models.usuario import CAMPOS_PERFIL_PROPIO, Usuario

__all__ = [
    "Actividad",
    "AgenteIA",
    "AprobacionEnvio",
    "Base",
    "Campana",
    "CAMPOS_PERFIL_PROPIO",
    "Comunicacion",
    "Configuracion",
    "Contacto",
    "CreatedAtMixin",
    "Documento",
    "Empresa",
    "EstadoCampana",
    "EstadoComunicacion",
    "EstadoLead",
    "EstadoNotificacion",
    "EstadoPlantilla",
    "EstadoReserva",
    "EstadoStand",
    "EstadoUsuario",
    "Estrategia",
    "Faq",
    "Lead",
    "Notificacion",
    "Paquete",
    "PrioridadLead",
    "Reserva",
    "RolUsuario",
    "Stand",
    "TimestampsMixin",
    "TipoStand",
    "TipoZona",
    "Usuario",
    "UUIDPrimaryKeyMixin",
    "Zona",
    "paquete_stand",
]
