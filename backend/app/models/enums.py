"""Enumeraciones de estados y roles del dominio.

Los valores coinciden con los documentados en `docs/02` y `docs/04`.
La validación de entrada se realiza con estos enums en Pydantic;
en base de datos se usan columnas de texto con CHECK constraints.
"""

import enum


class RolUsuario(str, enum.Enum):
    """Roles de usuario del sistema."""

    ADMIN = "admin"
    EJECUTIVO = "ejecutivo"
    PRESIDENCIA = "presidencia"


class EstadoUsuario(str, enum.Enum):
    """Estados de cuenta de usuario."""

    ACTIVO = "activo"
    BLOQUEADO = "bloqueado"
    INACTIVO = "inactivo"


class EstadoLead(str, enum.Enum):
    """Estados comerciales de un lead."""

    PROSPECTO = "prospecto"
    CONTACTADO = "contactado"
    INTERESADO = "interesado"
    PROPUESTA_ENVIADA = "propuesta_enviada"
    EN_NEGOCIACION = "en_negociacion"
    RESERVA_TEMPORAL = "reserva_temporal"
    RESERVADO = "reservado"
    VENDIDO = "vendido"
    DESCARTADO = "descartado"


class EstadoStand(str, enum.Enum):
    """Estados de un stand o espacio."""

    DISPONIBLE = "disponible"
    BLOQUEADO_TEMPORAL = "bloqueado_temporal"
    RESERVADO = "reservado"
    VENDIDO = "vendido"
    NO_DISPONIBLE = "no_disponible"


class EstadoReserva(str, enum.Enum):
    """Estados de una reserva."""

    BLOQUEADO = "bloqueado"
    RESERVADO = "reservado"
    VENDIDO = "vendido"
    EXPIRADO = "expirado"
    CANCELADO = "cancelado"


class PrioridadLead(str, enum.Enum):
    """Prioridad de seguimiento de un lead."""

    ALTA = "alta"
    MEDIA = "media"
    BAJA = "baja"


class TipoZona(str, enum.Enum):
    """Tipo de zona del recinto."""

    INTERIOR = "interior"
    EXTERIOR = "exterior"


class TipoStand(str, enum.Enum):
    """Tipo de espacio."""

    STAND = "stand"
    CANCHA = "cancha"
    ESPACIO_EXTERIOR = "espacio_exterior"


class EstadoComunicacion(str, enum.Enum):
    """Estados de una comunicación enviada."""

    ENVIADO = "enviado"
    ENTREGADO = "entregado"
    LEIDO = "leido"
    RESPONDIDO = "respondido"
    ERROR = "error"


class EstadoNotificacion(str, enum.Enum):
    """Estados de una notificación."""

    PENDIENTE = "pendiente"
    ENVIADO = "enviado"
    LEIDO = "leido"


class EstadoPlantilla(str, enum.Enum):
    """Estados de una plantilla de comunicación."""

    ACTIVA = "activa"
    INACTIVA = "inactiva"


class EstadoCampana(str, enum.Enum):
    """Estados de una campaña comercial."""

    BORRADOR = "borrador"
    APROBADA = "aprobada"
    ENVIANDO = "enviando"
    FINALIZADA = "finalizada"


class TipoActividad(str, enum.Enum):
    """Tipos de actividad del CRM."""

    LLAMADA = "llamada"
    NOTA = "nota"
    CORREO = "correo"
    WHATSAPP = "whatsapp"
    REUNION = "reunion"
    CAMBIO_ESTADO = "cambio_estado"


class OrigenRegistro(str, enum.Enum):
    """Origen de un registro de empresa o lead."""

    WEB = "web"
    CHAT = "chat"
    WHATSAPP = "whatsapp"
    IMPORTACION = "importacion"
    PROSPECCION = "prospeccion"
    MANUAL = "manual"
