"""Servicio de empresas y contactos: CRUD, duplicados e importación.

Reglas aplicadas (ver `docs/02` y `docs/04`):

- El ejecutivo solo ve y administra sus empresas asignadas.
- El administrador y presidencia ven todas (presidencia solo lectura).
- Los duplicados se validan por razón social, correo y WhatsApp.
- El origen registra quién cargó la empresa (web, chat, importación...).
- Soft delete: las empresas se desactivan, no se borran.
"""

import re
import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models.empresa import Contacto, Empresa
from app.models.enums import EstadoLead, OrigenRegistro
from app.models.lead import Lead
from app.models.usuario import Usuario
from app.schemas.empresa import (
    ContactoCreate,
    ContactoUpdate,
    EmpresaCreate,
    EmpresaUpdate,
    FilaImportada,
    ImportacionResultado,
)


class EmpresaNoEncontradaError(Exception):
    """La empresa indicada no existe o no pertenece al usuario."""


class DuplicadoError(Exception):
    """La empresa ya existe (razón social, correo o WhatsApp)."""


class ContactoNoEncontradoError(Exception):
    """El contacto indicado no existe."""


def _normalizar(texto: str | None) -> str:
    """Normaliza un texto para comparación (minúsculas, espacios simples)."""
    if not texto:
        return ""
    return " ".join(texto.lower().split())


def _solo_digitos(texto: str | None) -> str:
    return re.sub(r"\D", "", texto or "")


def _es_gestion(usuario: Usuario) -> bool:
    """El usuario puede ver todas las empresas (admin o presidencia)."""
    return usuario.rol in ("admin", "presidencia")


def _normalizar_razon_sql():
    """Expresión SQL: razón social normalizada (minúsculas, espacios simples)."""
    return func.lower(
        func.regexp_replace(func.trim(Empresa.razon_social), r"\s+", " ", "g")
    )


def buscar_duplicado(
    db: Session,
    razon_social: str | None = None,
    email: str | None = None,
    whatsapp: str | None = None,
    excluir_empresa_id: uuid.UUID | None = None,
) -> dict | None:
    """Busca duplicados por razón social, correo o WhatsApp.

    Devuelve `{"tipo", "empresa_id", "detalle"}` o `None`.
    """
    if razon_social:
        norm = _normalizar(razon_social)
        consulta = select(Empresa.id, Empresa.razon_social).where(
            _normalizar_razon_sql() == norm
        )
        if excluir_empresa_id:
            consulta = consulta.where(Empresa.id != excluir_empresa_id)
        fila = db.execute(consulta).first()
        if fila:
            return {
                "tipo": "razon_social",
                "empresa_id": fila.id,
                "detalle": f"Ya existe una empresa con razón social «{fila.razon_social}»",
            }

    if email:
        consulta = (
            select(Contacto.empresa_id, Empresa.razon_social)
            .join(Empresa, Empresa.id == Contacto.empresa_id)
            .where(func.lower(Contacto.email) == email.lower())
        )
        if excluir_empresa_id:
            consulta = consulta.where(Empresa.id != excluir_empresa_id)
        fila = db.execute(consulta.limit(1)).first()
        if fila:
            return {
                "tipo": "email",
                "empresa_id": fila.empresa_id,
                "detalle": f"El correo ya está registrado en «{fila.razon_social}»",
            }

    if whatsapp:
        digitos = _solo_digitos(whatsapp)
        if digitos:
            consulta = (
                select(Contacto.empresa_id, Empresa.razon_social)
                .join(Empresa, Empresa.id == Contacto.empresa_id)
                .where(
                    func.regexp_replace(Contacto.whatsapp, r"\D", "", "g") == digitos
                )
            )
            if excluir_empresa_id:
                consulta = consulta.where(Empresa.id != excluir_empresa_id)
            fila = db.execute(consulta.limit(1)).first()
            if fila:
                return {
                    "tipo": "whatsapp",
                    "empresa_id": fila.empresa_id,
                    "detalle": f"El WhatsApp ya está registrado en «{fila.razon_social}»",
                }

    return None


# ---------------------------------------------------------------------------
# Empresas
# ---------------------------------------------------------------------------
def crear_empresa(db: Session, datos: EmpresaCreate, usuario: Usuario) -> Empresa:
    """Crea una empresa validando duplicados y asignación de ejecutivo."""
    duplicado = buscar_duplicado(
        db,
        razon_social=datos.razon_social,
    )
    if duplicado:
        raise DuplicadoError(duplicado["detalle"])

    # Asignación: el ejecutivo que registra queda como responsable.
    if usuario.rol == "ejecutivo":
        ejecutivo_id = usuario.id
    else:
        ejecutivo_id = datos.ejecutivo_id

    empresa = Empresa(
        **datos.model_dump(exclude={"ejecutivo_id"}),
        ejecutivo_id=ejecutivo_id,
        creado_por=usuario.id,
    )
    db.add(empresa)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise DuplicadoError("La empresa ya existe")
    db.refresh(empresa)
    return empresa


def listar_empresas(
    db: Session,
    usuario: Usuario,
    q: str | None = None,
    estado: str | None = None,
    rubro: str | None = None,
    ejecutivo_id: uuid.UUID | None = None,
    incluir_inactivos: bool = False,
    skip: int = 0,
    limit: int = 100,
) -> list[Empresa]:
    """Lista empresas según visibilidad del usuario."""
    consulta = select(Empresa).order_by(Empresa.updated_at.desc())

    if not _es_gestion(usuario):
        consulta = consulta.where(
            or_(
                Empresa.ejecutivo_id == usuario.id,
                Empresa.creado_por == usuario.id,
            )
        )
    elif ejecutivo_id:
        consulta = consulta.where(Empresa.ejecutivo_id == ejecutivo_id)

    if not incluir_inactivos:
        consulta = consulta.where(Empresa.activo.is_(True))
    if estado:
        consulta = consulta.where(Empresa.estado == estado)
    if rubro:
        consulta = consulta.where(Empresa.rubro.ilike(f"%{rubro}%"))
    if q:
        patron = f"%{q}%"
        consulta = consulta.where(
            or_(
                Empresa.razon_social.ilike(patron),
                Empresa.nombre_comercial.ilike(patron),
                Empresa.rubro.ilike(patron),
                Empresa.ciudad.ilike(patron),
            )
        )
    consulta = consulta.offset(skip).limit(min(limit, 500))
    return list(db.scalars(consulta).all())


def obtener_empresa(
    db: Session, empresa_id: uuid.UUID, usuario: Usuario
) -> Empresa:
    """Obtiene una empresa visible para el usuario (con contactos cargados)."""
    consulta = (
        select(Empresa)
        .options(selectinload(Empresa.contactos))
        .where(Empresa.id == empresa_id)
    )
    empresa = db.scalar(consulta)
    if empresa is None:
        raise EmpresaNoEncontradaError("Empresa no encontrada")
    if not _es_gestion(usuario) and not (
        empresa.ejecutivo_id == usuario.id or empresa.creado_por == usuario.id
    ):
        raise EmpresaNoEncontradaError("Empresa no encontrada")
    return empresa


def actualizar_empresa(
    db: Session, empresa: Empresa, datos: EmpresaUpdate, usuario: Usuario
) -> Empresa:
    """Actualiza una empresa. La reasignación de ejecutivo es solo admin."""
    cambios = datos.model_dump(exclude_unset=True)

    if "ejecutivo_id" in cambios and usuario.rol != "admin":
        raise ValueError("Solo el administrador puede reasignar el ejecutivo")

    if cambios.get("razon_social"):
        duplicado = buscar_duplicado(
            db,
            razon_social=cambios["razon_social"],
            excluir_empresa_id=empresa.id,
        )
        if duplicado:
            raise DuplicadoError(duplicado["detalle"])

    for campo, valor in cambios.items():
        setattr(empresa, campo, valor)
    db.commit()
    db.refresh(empresa)
    return empresa


def desactivar_empresa(db: Session, empresa: Empresa) -> None:
    """Soft delete de una empresa (y sus leads activos)."""
    empresa.activo = False
    for lead in empresa.leads:
        lead.activo = False
    db.commit()


# ---------------------------------------------------------------------------
# Contactos
# ---------------------------------------------------------------------------
def crear_contacto(
    db: Session, empresa: Empresa, datos: ContactoCreate
) -> Contacto:
    """Crea un contacto validando duplicados por correo y WhatsApp."""
    duplicado = buscar_duplicado(
        db, email=datos.email, whatsapp=datos.whatsapp, excluir_empresa_id=None
    )
    if duplicado:
        raise DuplicadoError(duplicado["detalle"])

    contacto = Contacto(**datos.model_dump(), empresa_id=empresa.id)
    db.add(contacto)
    db.commit()
    db.refresh(contacto)
    return contacto


def listar_contactos(db: Session, empresa_id: uuid.UUID) -> list[Contacto]:
    """Lista los contactos de una empresa."""
    return list(
        db.scalars(
            select(Contacto)
            .where(Contacto.empresa_id == empresa_id)
            .order_by(Contacto.created_at.asc())
        ).all()
    )


def obtener_contacto(db: Session, contacto_id: uuid.UUID) -> Contacto:
    """Obtiene un contacto por id."""
    contacto = db.get(Contacto, contacto_id)
    if contacto is None:
        raise ContactoNoEncontradoError("Contacto no encontrado")
    return contacto


def actualizar_contacto(
    db: Session, contacto: Contacto, datos: ContactoUpdate
) -> Contacto:
    """Actualiza un contacto."""
    for campo, valor in datos.model_dump(exclude_unset=True).items():
        setattr(contacto, campo, valor)
    db.commit()
    db.refresh(contacto)
    return contacto


def desactivar_contacto(db: Session, contacto: Contacto) -> None:
    """Desactiva un contacto (soft delete)."""
    contacto.estado = "inactivo"
    db.commit()


# ---------------------------------------------------------------------------
# Importación de base de clientes
# ---------------------------------------------------------------------------
def importar_filas(
    db: Session,
    filas: list[dict],
    usuario: Usuario,
    nombre_archivo: str,
    ejecutivo_id: uuid.UUID | None = None,
) -> ImportacionResultado:
    """Importa filas de una base de clientes.

    - Valida duplicados por razón social, correo y WhatsApp.
    - Asigna automáticamente el ejecutivo importador (o el indicado por
      el administrador).
    - Crea empresa + contacto + lead (estado `prospecto`) por cada fila.
    """
    if usuario.rol == "ejecutivo":
        responsable = usuario.id
    else:
        responsable = ejecutivo_id

    resultado = ImportacionResultado(
        nombre_archivo=nombre_archivo,
        total_filas=len(filas),
        empresas_creadas=0,
        contactos_creados=0,
        leads_creados=0,
        filas=[],
    )

    for indice, fila in enumerate(filas, start=2):  # fila 1 = títulos
        razon_social = fila.get("razon_social")
        if not razon_social:
            resultado.filas.append(
                FilaImportada(
                    fila=indice,
                    razon_social=None,
                    resultado="error",
                    detalle="Falta la razón social",
                )
            )
            continue

        duplicado = buscar_duplicado(
            db,
            razon_social=razon_social,
            email=fila.get("contacto_email"),
            whatsapp=fila.get("contacto_whatsapp"),
        )
        if duplicado:
            resultado.filas.append(
                FilaImportada(
                    fila=indice,
                    razon_social=razon_social,
                    resultado="duplicada",
                    detalle=duplicado["detalle"],
                )
            )
            continue

        empresa = Empresa(
            razon_social=razon_social,
            nombre_comercial=fila.get("nombre_comercial"),
            rubro=fila.get("rubro"),
            ciudad=fila.get("ciudad"),
            pais=fila.get("pais"),
            sitio_web=fila.get("sitio_web"),
            estado=EstadoLead.PROSPECTO.value,
            origen=OrigenRegistro.IMPORTACION.value,
            ejecutivo_id=responsable,
            creado_por=usuario.id,
        )
        db.add(empresa)
        db.flush()  # obtiene el id sin confirmar la transacción

        hay_contacto = any(
            fila.get(campo)
            for campo in (
                "contacto_nombre",
                "contacto_cargo",
                "contacto_email",
                "contacto_whatsapp",
                "contacto_telefono",
            )
        )
        if hay_contacto:
            contacto = Contacto(
                empresa_id=empresa.id,
                nombre=fila.get("contacto_nombre") or "Contacto",
                cargo=fila.get("contacto_cargo"),
                email=fila.get("contacto_email"),
                whatsapp=fila.get("contacto_whatsapp"),
                telefono=fila.get("contacto_telefono"),
            )
            db.add(contacto)
            resultado.contactos_creados += 1

        lead = Lead(
            empresa_id=empresa.id,
            ejecutivo_id=responsable,
            origen=OrigenRegistro.IMPORTACION.value,
            rubro=fila.get("rubro"),
            estado=EstadoLead.PROSPECTO.value,
        )
        db.add(lead)
        resultado.leads_creados += 1
        resultado.empresas_creadas += 1

        resultado.filas.append(
            FilaImportada(
                fila=indice,
                razon_social=razon_social,
                resultado="creada",
                detalle=None,
            )
        )

    db.commit()
    return resultado
