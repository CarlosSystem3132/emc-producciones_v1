"""Servicio de usuarios: creación, edición, bloqueo y eliminación.

Reglas aplicadas (ver `docs/02` y `docs/04`):

- Solo el administrador crea, edita, bloquea, desactiva, elimina,
  cambia roles o restablece contraseñas.
- El ejecutivo solo edita su propio perfil (sin rol ni estado).
- Si un usuario tiene registros asociados, se bloquea/desactiva en lugar
  de eliminarse físicamente.
"""

import uuid

from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.actividad import Actividad
from app.models.comunicacion import Campana
from app.models.empresa import Empresa
from app.models.enums import EstadoUsuario
from app.models.lead import Lead
from app.models.notificacion import Notificacion
from app.models.reserva import Reserva
from app.models.stand import Stand
from app.models.usuario import CAMPOS_PERFIL_PROPIO, Usuario
from app.schemas.usuario import (
    ContrasenaCambio,
    PerfilUpdate,
    UsuarioCreate,
    UsuarioUpdate,
)


class EmailDuplicadoError(Exception):
    """El correo ya está registrado por otro usuario."""


class UsuarioNoEncontradoError(Exception):
    """El usuario indicado no existe."""


class ContrasenaInvalidaError(Exception):
    """La contraseña actual no coincide."""


def crear_usuario(
    db: Session, datos: UsuarioCreate, creado_por: uuid.UUID | None
) -> Usuario:
    """Crea un nuevo usuario (ejecutivo, presidencia o admin)."""
    usuario = Usuario(
        nombre_completo=datos.nombre_completo,
        email=datos.email.lower(),
        contrasena_hash=hash_password(datos.contrasena),
        telefono=datos.telefono,
        whatsapp=datos.whatsapp,
        correo_contacto=datos.correo_contacto,
        cargo=datos.cargo,
        experiencia=datos.experiencia,
        especialidad=datos.especialidad,
        foto_url=datos.foto_url,
        rol=datos.rol.value,
        estado=EstadoUsuario.ACTIVO.value,
        creado_por=creado_por,
    )
    db.add(usuario)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise EmailDuplicadoError(f"El correo {datos.email} ya está registrado")
    db.refresh(usuario)
    return usuario


def listar_usuarios(
    db: Session,
    rol: str | None = None,
    estado: str | None = None,
    busqueda: str | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[Usuario]:
    """Lista usuarios con filtros opcionales."""
    consulta = select(Usuario).order_by(Usuario.created_at.desc())
    if rol:
        consulta = consulta.where(Usuario.rol == rol)
    if estado:
        consulta = consulta.where(Usuario.estado == estado)
    if busqueda:
        patron = f"%{busqueda}%"
        consulta = consulta.where(
            or_(
                Usuario.nombre_completo.ilike(patron),
                Usuario.email.ilike(patron),
                Usuario.especialidad.ilike(patron),
            )
        )
    consulta = consulta.offset(skip).limit(min(limit, 500))
    return list(db.scalars(consulta).all())


def obtener_usuario(db: Session, usuario_id: uuid.UUID) -> Usuario:
    """Obtiene un usuario por id o lanza UsuarioNoEncontradoError."""
    usuario = db.get(Usuario, usuario_id)
    if usuario is None:
        raise UsuarioNoEncontradoError(f"Usuario {usuario_id} no encontrado")
    return usuario


def actualizar_usuario(
    db: Session, usuario: Usuario, datos: UsuarioUpdate
) -> Usuario:
    """Actualiza un usuario (campos del administrador, incluye rol/estado)."""
    cambios = datos.model_dump(exclude_unset=True)
    if "email" in cambios:
        cambios["email"] = cambios["email"].lower()
    if "rol" in cambios and cambios["rol"] is not None:
        cambios["rol"] = cambios["rol"].value
    if "estado" in cambios and cambios["estado"] is not None:
        cambios["estado"] = cambios["estado"].value

    for campo, valor in cambios.items():
        setattr(usuario, campo, valor)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise EmailDuplicadoError("El correo ya está registrado por otro usuario")
    db.refresh(usuario)
    return usuario


def actualizar_perfil(db: Session, usuario: Usuario, datos: PerfilUpdate) -> Usuario:
    """Actualiza el perfil propio. Ignora campos prohibidos (rol/estado)."""
    cambios = datos.model_dump(exclude_unset=True)

    contrasena = cambios.pop("contrasena", None)
    # Defensa en profundidad: solo se permiten campos del perfil propio.
    cambios = {k: v for k, v in cambios.items() if k in CAMPOS_PERFIL_PROPIO}

    for campo, valor in cambios.items():
        setattr(usuario, campo, valor)

    if contrasena:
        usuario.contrasena_hash = hash_password(contrasena)

    db.commit()
    db.refresh(usuario)
    return usuario


def cambiar_contrasena(
    db: Session, usuario: Usuario, datos: ContrasenaCambio
) -> None:
    """Cambia la contraseña del propio usuario validando la actual."""
    from app.core.security import verify_password

    if not verify_password(datos.contrasena_actual, usuario.contrasena_hash):
        raise ContrasenaInvalidaError("La contraseña actual no coincide")
    usuario.contrasena_hash = hash_password(datos.contrasena_nueva)
    db.commit()


def restablecer_contrasena(
    db: Session, usuario: Usuario, contrasena: str
) -> Usuario:
    """Restablece la contraseña de un usuario (solo administrador)."""
    usuario.contrasena_hash = hash_password(contrasena)
    db.commit()
    db.refresh(usuario)
    return usuario


def tiene_registros_asociados(db: Session, usuario_id: uuid.UUID) -> bool:
    """Indica si el usuario tiene registros comerciales asociados."""
    entidades = (
        (Empresa, "ejecutivo_id"),
        (Empresa, "creado_por"),
        (Lead, "ejecutivo_id"),
        (Stand, "ejecutivo_id"),
        (Reserva, "ejecutivo_id"),
        (Campana, "creado_por"),
        (Actividad, "usuario_id"),
        (Notificacion, "usuario_id"),
    )
    for entidad, campo in entidades:
        columna = getattr(entidad, campo)
        existe = db.scalar(select(columna).where(columna == usuario_id).limit(1))
        if existe is not None:
            return True
    return False


def eliminar_usuario(db: Session, usuario: Usuario) -> tuple[bool, str]:
    """Elimina un usuario.

    - Sin registros asociados: eliminación física.
    - Con registros asociados: desactivación (estado `inactivo`) para
      preservar la trazabilidad comercial.

    Devuelve `(eliminado_fisicamente, mensaje)`.
    """
    if tiene_registros_asociados(db, usuario.id):
        usuario.estado = EstadoUsuario.INACTIVO.value
        db.commit()
        return (
            False,
            "El usuario tiene registros asociados: se desactivó en lugar de "
            "eliminarse para conservar la trazabilidad",
        )

    db.delete(usuario)
    db.commit()
    return True, "Usuario eliminado"
