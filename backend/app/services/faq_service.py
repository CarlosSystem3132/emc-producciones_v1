"""Preguntas frecuentes y respuestas automáticas del chat.

Requerimiento (2026-11-27): el chat NO debe consumir consultas de IA para
información que el administrador ya registró (preguntas frecuentes,
stands, fechas, paquetes, etc.).

Orden de respuesta del chat:
1. Intención de disponibilidad → respuesta con datos REALES de la BD.
2. Preguntas frecuentes del administrador → respuesta automática.
3. Solo si no hay coincidencia → consulta al router de IA.

Las entradas se gestionan desde el panel (Administrador → Agentes IA →
Preguntas frecuentes).
"""

import re
import unicodedata

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.faq import Faq
from app.models.stand import Stand

# Palabras que no aportan al emparejamiento.
VACIAS = {
    "de", "la", "el", "los", "las", "un", "una", "y", "o", "u", "en", "para",
    "por", "con", "sin", "que", "cuando", "como", "cual", "cuales", "quien",
    "donde", "cuanto", "cuanta", "cuantos", "cuantas", "es", "son", "esta",
    "estan", "hay", "tiene", "tienen", "me", "mi", "tu", "su", "sus", "al",
    "del", "lo", "se", "nos", "yo", "usted", "ustedes", "hola", "gracias",
    "buenos", "buenas", "dias", "tardes", "noches", "por favor", "necesito",
    "quiero", "quisiera", "saber", "informacion", "información", "sobre",
    "evento", "expo", "feria",
}


def _normalizar(texto: str) -> str:
    """Minúsculas, sin acentos, sin puntuación."""
    texto = unicodedata.normalize("NFKD", texto or "")
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = texto.lower()
    return re.sub(r"[^a-z0-9\s]", " ", texto)


def _tokens(texto: str) -> set[str]:
    return {p for p in _normalizar(texto).split() if p and p not in VACIAS}


# ---------------------------------------------------------------------------
# Respuestas automáticas con datos reales (sin IA)
# ---------------------------------------------------------------------------
def _respuesta_disponibilidad(db: Session, pregunta: str) -> str | None:
    """Responde la ocupación/disponibilidad con datos reales de la BD."""
    normalizada = _normalizar(pregunta)
    claves = ("disponible", "disponibles", "disponibilidad", "ocupacion",
              "ocupado", "ocupados", "libre", "libres", "cuanto queda")
    if not any(clave in normalizada for clave in claves):
        return None

    stands = list(db.scalars(select(Stand)).all())
    if not stands:
        return "Todavía no hay stands cargados en el sistema. Consulta con un ejecutivo."

    total = len(stands)
    cuenta: dict[str, int] = {}
    for stand in stands:
        cuenta[stand.estado] = cuenta.get(stand.estado, 0) + 1
    disponibles = cuenta.get("disponible", 0)
    return (
        f"📊 Disponibilidad actual: {disponibles} de {total} stands disponibles. "
        f"Reservados: {cuenta.get('reservado', 0)} · En bloqueo temporal: "
        f"{cuenta.get('bloqueado_temporal', 0)} · Vendidos: {cuenta.get('vendido', 0)}. "
        "Te invito a elegir tu stand en el plano de la web."
    )


# ---------------------------------------------------------------------------
# Preguntas frecuentes del administrador
# ---------------------------------------------------------------------------
def buscar_respuesta(db: Session, pregunta: str) -> str | None:
    """Devuelve una respuesta automática si hay coincidencia; si no, None."""
    automatica = _respuesta_disponibilidad(db, pregunta)
    if automatica:
        return automatica

    tokens_pregunta = _tokens(pregunta)
    if not tokens_pregunta:
        return None

    mejor: Faq | None = None
    mejor_puntaje = 0

    for faq in db.scalars(select(Faq).where(Faq.activo.is_(True))).all():
        tokens_faq = _tokens(f"{faq.pregunta} {faq.palabras_clave or ''}")
        comunes = tokens_pregunta & tokens_faq
        puntaje = len(comunes)
        # Las palabras clave registradas pesan el doble.
        claves = _tokens(faq.palabras_clave or "")
        puntaje += len(tokens_pregunta & claves)
        if puntaje > mejor_puntaje:
            mejor_puntaje = puntaje
            mejor = faq

    # Umbral: al menos 2 coincidencias para responder automáticamente.
    if mejor is not None and mejor_puntaje >= 2:
        return mejor.respuesta
    return None


# ---------------------------------------------------------------------------
# CRUD (usado por los endpoints /faq)
# ---------------------------------------------------------------------------
def listar_faqs(db: Session, solo_activas: bool = False) -> list[Faq]:
    """Lista las preguntas frecuentes."""
    consulta = select(Faq).order_by(Faq.created_at.asc())
    if solo_activas:
        consulta = consulta.where(Faq.activo.is_(True))
    return list(db.scalars(consulta).all())


def crear_faq(
    db: Session, pregunta: str, respuesta: str, palabras_clave: str | None
) -> Faq:
    """Crea una pregunta frecuente."""
    faq = Faq(
        pregunta=pregunta, respuesta=respuesta, palabras_clave=palabras_clave
    )
    db.add(faq)
    db.commit()
    db.refresh(faq)
    return faq


def actualizar_faq(db: Session, faq: Faq, cambios: dict) -> Faq:
    """Actualiza una pregunta frecuente."""
    for campo, valor in cambios.items():
        setattr(faq, campo, valor)
    db.commit()
    db.refresh(faq)
    return faq


def eliminar_faq(db: Session, faq: Faq) -> None:
    """Elimina una pregunta frecuente."""
    db.delete(faq)
    db.commit()
