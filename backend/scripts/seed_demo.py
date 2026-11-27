"""Datos de ejemplo para demostración y pruebas.

Crea (idempotente):
- 4 ejecutivos de ventas con WhatsApp y correo.
- 5 empresas con contacto y lead asignados equitativamente.
- Plantillas de ejemplo (invitación, propuesta, contrato, nutrición).
- Preguntas frecuentes del chat (respuestas automáticas).

Uso (desde la carpeta `backend/`):

    python scripts/seed_demo.py

Las contraseñas de los ejecutivos de ejemplo son `demo12345` (cambiar
desde el panel en un entorno real).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select  # noqa: E402

from app.core.database import SessionLocal  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.models.comunicacion import Plantilla  # noqa: E402
from app.models.empresa import Contacto, Empresa  # noqa: E402
from app.models.enums import EstadoLead, EstadoUsuario, RolUsuario  # noqa: E402
from app.models.faq import Faq  # noqa: E402
from app.models.lead import Lead  # noqa: E402
from app.models.usuario import Usuario  # noqa: E402

CONTRASENA_DEMO = "demo12345"

EJECUTIVOS = [
    {
        "nombre_completo": "Ana Pérez Mamani",
        "email": "ana.perez@emc.bo",
        "whatsapp": "59170011111",
        "correo_contacto": "ana.perez@emc.bo",
        "cargo": "Ejecutiva de ventas",
        "especialidad": "Urbanizaciones y condominios",
    },
    {
        "nombre_completo": "Carlos Rojas Lima",
        "email": "carlos.rojas@emc.bo",
        "whatsapp": "59170022222",
        "correo_contacto": "carlos.rojas@emc.bo",
        "cargo": "Ejecutivo de ventas",
        "especialidad": "Maquinaria pesada y equipos",
    },
    {
        "nombre_completo": "María Condori Vargas",
        "email": "maria.condori@emc.bo",
        "whatsapp": "59170033333",
        "correo_contacto": "maria.condori@emc.bo",
        "cargo": "Ejecutiva de ventas",
        "especialidad": "Materiales de construcción",
    },
    {
        "nombre_completo": "Luis Fernández Soto",
        "email": "luis.fernandez@emc.bo",
        # Sin WhatsApp registrado: se notifica solo por panel y correo
        # (prueba de la regla de notificación).
        "whatsapp": None,
        "correo_contacto": "luis.fernandez@emc.bo",
        "cargo": "Ejecutivo de ventas",
        "especialidad": "Arquitectura y diseño",
    },
]

EMPRESAS = [
    {
        "razon_social": "Cerabol S.A.",
        "nombre_comercial": "Cerabol",
        "rubro": "ceramica",
        "ciudad": "Cochabamba",
        "pais": "Bolivia",
        "sitio_web": "https://www.cerabol.com.bo",
        "contacto": {
            "nombre": "Juan Ruiz",
            "cargo": "Gerente Comercial",
            "email": "juan.ruiz@cerabol.com.bo",
            "whatsapp": "59171111111",
        },
    },
    {
        "razon_social": "Soboce S.A.",
        "nombre_comercial": "Soboce",
        "rubro": "cemento",
        "ciudad": "La Paz",
        "pais": "Bolivia",
        "sitio_web": "https://www.soboce.com",
        "contacto": {
            "nombre": "Marcela Vargas",
            "cargo": "Jefa de Marketing",
            "email": "mvargas@soboce.com",
            "whatsapp": "59172222222",
        },
    },
    {
        "razon_social": "Grupo Colinas del Urubo",
        "nombre_comercial": "Colinas del Urubo",
        "rubro": "urbanizaciones",
        "ciudad": "Santa Cruz",
        "pais": "Bolivia",
        "sitio_web": "https://www.colinasdelurubo.com",
        "contacto": {
            "nombre": "Rodrigo Paz",
            "cargo": "Director Comercial",
            "email": "rpaz@colinasdelurubo.com",
            "whatsapp": "59173333333",
        },
    },
    {
        "razon_social": "Ferrotodo Ltda.",
        "nombre_comercial": "Ferrotodo",
        "rubro": "cerrajeria",
        "ciudad": "El Alto",
        "pais": "Bolivia",
        "sitio_web": None,
        "contacto": {
            "nombre": "Elena Quispe",
            "cargo": "Propietaria",
            "email": "elena.quispe@ferrotodo.bo",
            "whatsapp": "59174444444",
        },
    },
    {
        "razon_social": "Gregomaq S.R.L.",
        "nombre_comercial": "Gregomaq",
        "rubro": "maquinaria pesada",
        "ciudad": "Santa Cruz",
        "pais": "Bolivia",
        "sitio_web": "https://www.gregomaq.com",
        "contacto": {
            "nombre": "Fernando Gutiérrez",
            "cargo": "Gerente General",
            "email": "fgutierrez@gregomaq.com",
            "whatsapp": "59175555555",
        },
    },
]

PLANTILLAS = [
    {
        "nombre": "Invitación general (email)",
        "tipo": "invitacion",
        "canal": "email",
        "contenido": (
            "Estimado/a {{nombre_contacto}}:\n\n"
            "En representación de EMC Producciones, nos complace invitar a "
            "{{razon_social}} a participar de {{evento}}, que se realizará del "
            "21 al 23 de abril de 2027 en el Polideportivo Héroes de Octubre, "
            "El Alto.\n\n"
            "La tarifa oficial es de $us 98/m² (stand de 9 m² = $us 882) e "
            "incluye estructura modular, cenefa, iluminación y acreditaciones. "
            "Reserve su stand en {{enlace_reserva}}.\n\n"
            "Quedo a su disposición,\n{{ejecutivo_nombre}}\n"
            "WhatsApp: {{ejecutivo_whatsapp}} · Correo: {{ejecutivo_correo}}"
        ),
    },
    {
        "nombre": "Invitación corta (WhatsApp)",
        "tipo": "invitacion",
        "canal": "whatsapp",
        "contenido": (
            "¡Hola {{nombre_contacto}}! 👋 Soy {{ejecutivo_nombre}} de EMC "
            "Producciones. Invitamos a {{razon_social}} a la {{evento}} "
            "(21-23 abril 2027, El Alto). Stands desde $us 882 (9 m²). "
            "¿Coordinamos una llamada? Reserva en {{enlace_reserva}}"
        ),
    },
    {
        "nombre": "Propuesta comercial (email)",
        "tipo": "propuesta",
        "canal": "email",
        "contenido": (
            "Estimado/a {{nombre_contacto}}:\n\n"
            "Según nuestra conversación, enviamos la propuesta comercial para "
            "{{razon_social}} en {{evento}}.\n\n"
            "Opciones: stand individual de 9 m² ($us 882) o paquetes de "
            "auspicio Oro ($us 2.500), Platino ($us 4.500) y Diamante "
            "($us 7.500) con beneficios adicionales de visibilidad.\n\n"
            "La propuesta detallada se adjunta en PDF. Quedo atento/a a sus "
            "comentarios.\n\n{{ejecutivo_nombre}} · {{ejecutivo_correo}}"
        ),
    },
    {
        "nombre": "Contrato y cierre (email)",
        "tipo": "contrato",
        "canal": "email",
        "contenido": (
            "Estimado/a {{nombre_contacto}}:\n\n"
            "Para formalizar la participación de {{razon_social}} en "
            "{{evento}}, adjuntamos el contrato y los datos para el pago. "
            "Recuerde que la ubicación elegida queda reservada al firmar.\n\n"
            "Cualquier consulta, escríbame a {{ejecutivo_correo}}.\n\n"
            "{{ejecutivo_nombre}} · EMC Producciones"
        ),
    },
    {
        "nombre": "Nutrición post-evento (email)",
        "tipo": "nutricion",
        "canal": "email",
        "contenido": (
            "Estimado/a {{nombre_contacto}}:\n\n"
            "Gracias por su interés en {{evento}}. Aún quedan stands "
            "disponibles y podemos ofrecerle una ubicación preferencial. "
            "Si desea reconsiderar la participación, con gusto le envío la "
            "propuesta actualizada.\n\n{{ejecutivo_nombre}}"
        ),
    },
]

FAQS = [
    {
        "pregunta": "¿Cuándo y dónde se realiza el evento?",
        "palabras_clave": "fecha, fechas, cuando, lugar, sede, donde",
        "respuesta": (
            "📍 La Expo Inmobiliaria y Construcción Internacional EMC "
            "(EXPOINCO 2027) se realiza del 21 al 23 de abril de 2027 en el "
            "Polideportivo Héroes de Octubre, El Alto, La Paz - Bolivia."
        ),
    },
    {
        "pregunta": "¿Cuánto cuesta un stand?",
        "palabras_clave": "precio, precios, costo, cuesta, tarifa, cuanto",
        "respuesta": (
            "💰 La tarifa oficial es de $us 98 por m². Un stand estándar de "
            "9 m² (3 × 3 m) cuesta $us 882, e incluye estructura modular, "
            "paneles, cenefa con el nombre de su empresa, iluminación LED, "
            "toma eléctrica, acreditaciones e inclusión en el catálogo web."
        ),
    },
    {
        "pregunta": "¿Qué paquetes de auspicio tienen?",
        "palabras_clave": "paquete, paquetes, auspicio, oro, platino, diamante",
        "respuesta": (
            "🏆 Tenemos 3 paquetes de auspicio:\n"
            "· ORO $us 2.500 — stand 9 m² preferencial, logo en material y "
            "redes, menciones, 3 credenciales.\n"
            "· PLATINO $us 4.500 — stand 18 m² en esquina/acceso norte, logo "
            "en pórtico, entrevista en medios, 6 credenciales + pases VIP, "
            "espacio en conferencias.\n"
            "· DIAMANTE $us 7.500 — isla central de 36 m² con diseño libre, "
            "presencia nacional e internacional, Rueda de Negocios VIP, "
            "10 credenciales + pases ilimitados, presencia en Santa Cruz y "
            "Miami."
        ),
    },
    {
        "pregunta": "¿Cómo reservo un stand?",
        "palabras_clave": "reserva, reservar, bloqueo, stand, apartar",
        "respuesta": (
            "🗺️ Elija su stand en el plano interactivo de nuestra web y "
            "complete el formulario de reserva. El stand queda bloqueado "
            "30 minutos mientras un ejecutivo se pone en contacto con usted. "
            "Si necesita más tiempo, el ejecutivo puede extender el bloqueo."
        ),
    },
    {
        "pregunta": "¿Qué incluye el stand?",
        "palabras_clave": "incluye, incluido, que lleva, equipamiento",
        "respuesta": (
            "🔧 Cada stand incluye: estructura modular de aluminio, panel de "
            "fondo y laterales blancos, cenefa con nombre de la empresa, "
            "iluminación spot LED orientable, un punto de toma eléctrica "
            "monofásica, acreditaciones para personal expositor e inclusión "
            "en el catálogo y directorio web."
        ),
    },
    {
        "pregunta": "¿Tienen espacios para maquinaria pesada?",
        "palabras_clave": "maquinaria, pesada, exterior, afuera, equipos",
        "respuesta": (
            "🏗️ Sí. Además de los 52 stands interiores, contamos con espacios "
            "exteriores destinados a maquinaria pesada. Un ejecutivo puede "
            "mostrarle la disponibilidad y las condiciones."
        ),
    },
    {
        "pregunta": "¿Cuántos visitantes se esperan?",
        "palabras_clave": "visitantes, publico, asistentes, personas",
        "respuesta": (
            "🤝 Esperamos más de 25.000 tomadores de decisión: empresarios "
            "del sector inmobiliario, profesionales de la construcción e "
            "inversores nacionales e internacionales."
        ),
    },
    {
        "pregunta": "¿Cómo contacto a un ejecutivo?",
        "palabras_clave": "contacto, ejecutivo, whatsapp, telefono, hablar",
        "respuesta": (
            "📞 Puede escribirnos por WhatsApp al +591 788 73 090 (reservas) "
            "o al +591 681 66 068 (información general). También déjenos sus "
            "datos en el formulario de la web y un ejecutivo lo contactará."
        ),
    },
]


def main() -> None:
    db = SessionLocal()
    try:
        # --------------------------------------------------------------
        # Ejecutivos
        # --------------------------------------------------------------
        ejecutivos_creados = 0
        for datos in EJECUTIVOS:
            existe = db.scalar(
                select(Usuario).where(Usuario.email == datos["email"])
            )
            if existe is not None:
                continue
            db.add(
                Usuario(
                    **datos,
                    contrasena_hash=hash_password(CONTRASENA_DEMO),
                    rol=RolUsuario.EJECUTIVO.value,
                    estado=EstadoUsuario.ACTIVO.value,
                )
            )
            ejecutivos_creados += 1
        db.commit()

        ejecutivos = list(
            db.scalars(
                select(Usuario).where(Usuario.rol == RolUsuario.EJECUTIVO.value)
            ).all()
        )

        # --------------------------------------------------------------
        # Empresas + contacto + lead (distribución equitativa)
        # --------------------------------------------------------------
        empresas_creadas = 0
        for indice, datos in enumerate(EMPRESAS):
            existe = db.scalar(
                select(Empresa).where(Empresa.razon_social == datos["razon_social"])
            )
            if existe is not None:
                continue

            datos_contacto = datos.pop("contacto")
            ejecutivo = ejecutivos[indice % len(ejecutivos)] if ejecutivos else None

            empresa = Empresa(
                **datos,
                estado=EstadoLead.INTERESADO.value if indice % 2 == 0 else EstadoLead.CONTACTADO.value,
                origen="importacion",
                ejecutivo_id=ejecutivo.id if ejecutivo else None,
            )
            db.add(empresa)
            db.flush()

            db.add(
                Contacto(
                    empresa_id=empresa.id,
                    **datos_contacto,
                )
            )
            db.add(
                Lead(
                    empresa_id=empresa.id,
                    ejecutivo_id=ejecutivo.id if ejecutivo else None,
                    origen="importacion",
                    rubro=datos.get("rubro"),
                    estado=empresa.estado,
                    prioridad="alta" if indice == 0 else "media",
                )
            )
            empresas_creadas += 1
        db.commit()

        # --------------------------------------------------------------
        # Plantillas de ejemplo (globales del administrador)
        # --------------------------------------------------------------
        plantillas_creadas = 0
        for datos in PLANTILLAS:
            existe = db.scalar(
                select(Plantilla).where(Plantilla.nombre == datos["nombre"])
            )
            if existe is not None:
                continue
            db.add(Plantilla(**datos, ambito="global"))
            plantillas_creadas += 1
        db.commit()

        # --------------------------------------------------------------
        # Preguntas frecuentes del chat
        # --------------------------------------------------------------
        faqs_creadas = 0
        for datos in FAQS:
            existe = db.scalar(
                select(Faq).where(Faq.pregunta == datos["pregunta"])
            )
            if existe is not None:
                continue
            db.add(Faq(**datos, activo=True))
            faqs_creadas += 1
        db.commit()

        print(
            "Datos de ejemplo listos:"
            f" {ejecutivos_creados} ejecutivos, {empresas_creadas} empresas"
            f" (con contacto y lead), {plantillas_creadas} plantillas,"
            f" {faqs_creadas} preguntas frecuentes."
        )
        if ejecutivos:
            print(f"Contraseña de los ejecutivos demo: {CONTRASENA_DEMO}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
