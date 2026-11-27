"""Endpoints públicos (sin autenticación): plano, paquetes y reserva web.

- `GET /publico/stands`: disponibilidad para el plano interactivo.
- `GET /publico/paquetes`: paquetes activos.
- `POST /publico/reservas`: formulario de registro y reserva de la web.

El formulario público crea empresa + contacto + lead + reserva con
bloqueo temporal de 30 minutos (ver `docs/06`).
"""

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.deps import DbSession
from app.models.empresa import Contacto, Empresa
from app.models.enums import EstadoLead, OrigenRegistro
from app.models.lead import Lead
from app.models.paquete import Paquete
from app.models.stand import Stand, Zona
from app.schemas.inventario import PaqueteOut, StandPublicoOut
from app.schemas.reserva import ReservaWebCreate, ReservaWebOut
from app.services import empresa_service, reserva_service
from app.services.reserva_service import StandNoDisponibleError

router = APIRouter()


@router.get(
    "/stands",
    response_model=list[StandPublicoOut],
    summary="Disponibilidad de stands (plano público)",
    description=(
        "Devuelve los stands con su estado actual para el plano "
        "interactivo. Los estados no disponibles se muestran como "
        "reservados en el plano."
    ),
)
def stands_publicos(db: DbSession) -> list[dict]:
    """Lista los stands con su disponibilidad."""
    filas = db.execute(
        select(Stand.codigo, Stand.tipo, Stand.dimensiones, Stand.precio_base,
               Stand.descripcion, Stand.estado, Zona.nombre)
        .join(Zona, Zona.id == Stand.zona_id)
        .order_by(Stand.codigo.asc())
    ).all()
    return [
        {
            "codigo": fila.codigo,
            "zona": fila.nombre,
            "tipo": fila.tipo,
            "dimensiones": fila.dimensiones,
            "precio_base": fila.precio_base,
            "descripcion": fila.descripcion,
            "estado": fila.estado,
        }
        for fila in filas
    ]


@router.get(
    "/paquetes",
    response_model=list[PaqueteOut],
    summary="Paquetes activos",
)
def paquetes_publicos(db: DbSession) -> list[Paquete]:
    """Lista los paquetes activos."""
    return list(
        db.scalars(
            select(Paquete)
            .where(Paquete.estado == "activo")
            .order_by(Paquete.nombre.asc())
        ).all()
    )


@router.post(
    "/registro",
    status_code=status.HTTP_201_CREATED,
    summary="Registro de empresa desde el frontend (Agente 4)",
    description=(
        "Registra la empresa y su contacto desde el formulario web. "
        "Asigna un ejecutivo de forma equitativa, lo notifica "
        "(panel + correo + WhatsApp) y dispara la comunicación inicial "
        "según la configuración (`envio_registro_web`)."
    ),
)
def registrar_empresa(
    datos: ReservaWebCreate,
    db: DbSession,
) -> dict:
    """Formulario público de registro de empresa (sin reserva de stand)."""
    from app.services import agente_service

    duplicado = empresa_service.buscar_duplicado(
        db, razon_social=datos.empresa.razon_social
    )
    if duplicado:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=duplicado["detalle"],
        )

    empresa = Empresa(
        **datos.empresa.model_dump(),
        estado=EstadoLead.PROSPECTO.value,
        origen=OrigenRegistro.WEB.value,
    )
    db.add(empresa)
    db.flush()
    contacto = Contacto(**datos.contacto.model_dump(), empresa_id=empresa.id)
    db.add(contacto)
    lead = Lead(
        empresa_id=empresa.id,
        origen=OrigenRegistro.WEB.value,
        rubro=datos.empresa.rubro,
        estado=EstadoLead.PROSPECTO.value,
    )
    db.add(lead)
    db.commit()

    resumen = agente_service.acciones_post_registro(db, empresa, contacto, lead)
    return {
        "empresa_id": str(empresa.id),
        "mensaje": (
            f"Registro recibido: {empresa.razon_social}. Un ejecutivo se "
            "comunicará contigo pronto."
        ),
        "agente_ia": resumen,
    }


@router.post(
    "/reservas",
    response_model=ReservaWebOut,
    status_code=status.HTTP_201_CREATED,
    summary="Solicitar reserva de stand (formulario web)",
    description=(
        "Registra la empresa, crea el lead y bloquea el stand por "
        "30 minutos. El ejecutivo asignado recibe la notificación."
    ),
)
def solicitar_reserva(
    datos: ReservaWebCreate,
    db: DbSession,
) -> ReservaWebOut:
    """Formulario público de registro y reserva."""
    try:
        reserva, empresa = reserva_service.crear_reserva_web(db, datos)
    except StandNoDisponibleError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))
    except Exception as error:  # duplicados u otros errores de registro
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)
        )

    return ReservaWebOut(
        reserva_id=reserva.id,
        stand_codigo=datos.stand_codigo,
        estado=reserva.estado,
        fecha_expiracion=reserva.fecha_expiracion,
        mensaje=(
            f"Reserva temporal registrada para {empresa.razon_social}. "
            f"El stand quedará bloqueado 30 minutos mientras un ejecutivo "
            f"se pone en contacto contigo."
        ),
    )
