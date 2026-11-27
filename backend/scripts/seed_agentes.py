"""Semilla de agentes de IA y configuraciones base.

Crea los 4 agentes con objetivo, meta, reglas y prompt por defecto
(editables desde el panel del administrador) y las configuraciones
por acción (automático / confirmación).

Uso (desde la carpeta `backend/`):

    python scripts/seed_agentes.py

Idempotente: no duplica agentes ni configuraciones existentes.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select  # noqa: E402

from app.core.database import SessionLocal  # noqa: E402
from app.models.agente import AgenteIA  # noqa: E402
from app.services import config_service  # noqa: E402

AGENTES = [
    {
        "clave": "estrategia",
        "nombre": "Agente 1 · Estrategia Comercial",
        "descripcion": (
            "Analiza el objetivo, la meta y las reglas definidas por el "
            "administrador y propone la estrategia comercial para su "
            "aprobación. Una vez aprobada, la coordina con los demás agentes."
        ),
        "objetivo": (
            "Alcanzar el 100% de ocupación de los stands interiores y "
            "espacios exteriores de maquinaria pesada de EXPOINCO 2027."
        ),
        "meta": (
            "52 stands vendidos y espacios exteriores comprometidos antes "
            "del 21 de abril de 2027."
        ),
        "reglas": (
            "- No prometer precios fuera de la tarifa oficial ($us 98/m²).\n"
            "- Toda propuesta requiere aprobación humana antes de enviarse.\n"
            "- Priorizar rubros con mayor capacidad de pago (urbanizaciones, "
            "maquinaria pesada, cemento).\n"
            "- Mantener la frecuencia de contacto (máx. 1 comunicación/día "
            "por empresa)."
        ),
        "prompt_sistema": (
            "Eres un estratega comercial senior de ferias internacionales."
        ),
    },
    {
        "clave": "prospeccion",
        "nombre": "Agente 2 · Prospección de Empresas",
        "descripcion": (
            "Investiga y busca empresas objetivo en la web, redes sociales "
            "y Google Maps según la estrategia aprobada. Registra nombre, "
            "correo y WhatsApp/teléfono (obligatorios cuando existen) y "
            "deja los demás campos vacíos si no se encuentran. Las empresas "
            "se reparten equitativamente entre los ejecutivos."
        ),
        "objetivo": (
            "Ampliar la cartera de empresas objetivo con datos de contacto "
            "verificables para la captación comercial."
        ),
        "meta": "Incorporar 20 a 30 empresas nuevas por semana según la estrategia.",
        "reglas": (
            "- Registrar SOLO datos reales encontrados; nunca inventar "
            "correos ni teléfonos.\n"
            "- Validar duplicados antes de registrar (razón social, correo, "
            "WhatsApp).\n"
            "- Distribuir equitativamente entre ejecutivos activos.\n"
            "- Dejar vacíos los campos no encontrados para completar después."
        ),
        "prompt_sistema": (
            "Eres un investigador comercial experto en prospección B2B."
        ),
    },
    {
        "clave": "difusion",
        "nombre": "Agente 3 · Difusión Comercial",
        "descripcion": (
            "Organiza los envíos de invitación, propuesta y contrato a las "
            "empresas usando las plantillas (por defecto las del "
            "administrado; el ejecutivo puede usar las suyas). Los envíos "
            "son automáticos o requieren confirmación del ejecutivo según "
            "la configuración."
        ),
        "objetivo": (
            "Mantener la comunicación comercial activa con cada empresa "
            "según su etapa en el embudo de ventas."
        ),
        "meta": "Cada empresa activa reciba la comunicación de su etapa sin saturarla.",
        "reglas": (
            "- Respetar el control de frecuencia (máx. 1 comunicación/día "
            "por empresa y canal).\n"
            "- Usar la plantilla personal del ejecutivo si existe; si no, "
            "la global del administrador.\n"
            "- En modo confirmación, ningún mensaje sale sin aprobación del "
            "ejecutivo.\n"
            "- Registrar toda comunicación en el historial."
        ),
        "prompt_sistema": (
            "Eres un coordinador de campañas comerciales B2B meticuloso."
        ),
    },
    {
        "clave": "registro",
        "nombre": "Agente 4 · Registro y Reservas Web",
        "descripcion": (
            "Procesa los registros y solicitudes de reserva del formulario "
            "web: registra la empresa, asigna un ejecutivo de forma "
            "equitativa, notifica al ejecutivo (panel + correo + WhatsApp) "
            "y dispara la comunicación inicial según la configuración."
        ),
        "objetivo": (
            "Que ninguna empresa que se registre desde la web quede sin "
            "atención ni seguimiento."
        ),
        "meta": "100% de registros web atendidos y notificados en menos de 5 minutos.",
        "reglas": (
            "- Asignar siempre un ejecutivo (distribución equitativa).\n"
            "- Notificar por panel + correo; WhatsApp solo si el ejecutivo "
            "tiene número registrado.\n"
            "- Enviar la invitación de bienvenida automáticamente o según "
            "configuración.\n"
            "- Nunca compartir datos sensibles en las notificaciones."
        ),
        "prompt_sistema": (
            "Eres el asistente de captación web de EXPOINCO 2027."
        ),
    },
]


def main() -> None:
    db = SessionLocal()
    try:
        creados = 0
        for datos in AGENTES:
            existe = db.scalar(
                select(AgenteIA).where(AgenteIA.clave == datos["clave"])
            )
            if existe is not None:
                continue
            db.add(
                AgenteIA(
                    **datos,
                    modo="confirmacion",
                    activo=True,
                )
            )
            creados += 1

        config_service.listar_configuraciones(db)  # crea las que falten
        db.commit()

        if creados:
            print(f"Agentes creados: {creados}. Configuraciones base listas.")
        else:
            print("Los agentes ya existían; no se duplicó nada.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
