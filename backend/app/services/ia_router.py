"""Router de IA multi-proveedor con fallback automático por cuota.

Diseño (petición del cliente, 2026-11-26):

- Se usan proveedores de **plan gratuito** (Gemini, Groq, OpenRouter,
  Mistral) más DeepSeek como respaldo.
- El orden de prioridad se configura con `IA_ORDEN`.
- Cada proveedor lleva su contador diario de consultas. Cuando uno se
  **agota** (respuesta 429 / cuota excedida) o alcanza su límite diario
  (`IA_LIMITE_DIARIO`), el router pasa automáticamente al siguiente.
- El estado diario se persiste en `STORAGE_DIR/uso_ia.json` para que el
  reinicio del servicio no reinicie los contadores del día.
- Cuando se contrate un plan de pago, basta con poner primero ese
  proveedor en `IA_ORDEN` (o quitar los gratuitos).

Todos los proveedores usan la interfaz compatible con OpenAI
(`/chat/completions`), incluido Gemini.
"""

import json
import os
import threading
from dataclasses import dataclass
from datetime import date, datetime, timezone

import httpx

from app.core.config import settings

# Timeout de cada llamada al proveedor (segundos).
TIMEOUT_IA = 45

# Errores que indican cuota agotada / límite de tasa.
SENALES_CUOTA = ("429", "quota", "rate limit", "rate_limit", "too many requests", "exceeded")


class SinProveedoresIAError(Exception):
    """Ningún proveedor de IA está disponible (cuotas agotadas o sin claves)."""


class ErrorProveedorIAError(Exception):
    """Todos los proveedores fallaron con error no relacionado a cuota."""


@dataclass
class ProveedorIA:
    """Proveedor de IA accesible por la interfaz compatible con OpenAI."""

    nombre: str
    base_url: str
    api_key: str
    modelo: str
    limite_diario: int


def _ficha(nombre: str) -> ProveedorIA | None:
    """Construye la ficha del proveedor si tiene API key configurada."""
    claves = {
        "gemini": (settings.gemini_api_key, settings.ia_modelo_gemini,
                   "https://generativelanguage.googleapis.com/v1beta/openai"),
        "groq": (settings.groq_api_key, settings.ia_modelo_groq,
                 "https://api.groq.com/openai/v1"),
        "openrouter": (settings.openrouter_api_key, settings.ia_modelo_openrouter,
                       "https://openrouter.ai/api/v1"),
        "mistral": (settings.mistral_api_key, settings.ia_modelo_mistral,
                    "https://api.mistral.ai/v1"),
        "deepseek": (settings.deepseek_api_key, settings.deepseek_model,
                     f"{settings.deepseek_base_url}/v1"),
    }
    if nombre not in claves:
        return None
    clave, modelo, base_url = claves[nombre]
    if not clave:
        return None
    return ProveedorIA(
        nombre=nombre,
        base_url=base_url,
        api_key=clave,
        modelo=modelo,
        limite_diario=settings.ia_limite_diario,
    )


def proveedores_activos() -> list[ProveedorIA]:
    """Proveedores con API key, en el orden configurado en `IA_ORDEN`."""
    orden = [p.strip() for p in settings.ia_orden.split(",") if p.strip()]
    resultado: list[ProveedorIA] = []
    for nombre in orden:
        ficha = _ficha(nombre)
        if ficha is not None:
            resultado.append(ficha)
    return resultado


# ---------------------------------------------------------------------------
# Estado diario de uso (persistido en STORAGE_DIR/uso_ia.json)
# ---------------------------------------------------------------------------
_lock = threading.Lock()


def _ruta_estado() -> str:
    return os.path.join(settings.storage_dir, "uso_ia.json")


def _cargar_estado() -> dict:
    try:
        with open(_ruta_estado(), encoding="utf-8") as archivo:
            estado = json.load(archivo)
        return estado if isinstance(estado, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _guardar_estado(estado: dict) -> None:
    try:
        os.makedirs(settings.storage_dir, exist_ok=True)
        with open(_ruta_estado(), "w", encoding="utf-8") as archivo:
            json.dump(estado, archivo, ensure_ascii=False, indent=2)
    except OSError:
        pass  # el conteo es best-effort


def _hoy() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def _ficha_estado(estado: dict, nombre: str) -> dict:
    """Ficha del proveedor, reiniciada si el registro es de otro día."""
    ficha = estado.get(nombre)
    if not isinstance(ficha, dict) or ficha.get("fecha") != _hoy():
        ficha = {"fecha": _hoy(), "consultas": 0, "agotado": False}
        estado[nombre] = ficha
    return ficha


def registrar_consulta(nombre: str) -> None:
    """Suma una consulta exitosa al proveedor."""
    with _lock:
        estado = _cargar_estado()
        ficha = _ficha_estado(estado, nombre)
        ficha["consultas"] = int(ficha.get("consultas", 0)) + 1
        _guardar_estado(estado)


def marcar_agotado(nombre: str) -> None:
    """Marca el proveedor como agotado por el resto del día (UTC)."""
    with _lock:
        estado = _cargar_estado()
        ficha = _ficha_estado(estado, nombre)
        ficha["agotado"] = True
        _guardar_estado(estado)


def estado_proveedores() -> list[dict]:
    """Estado de uso de cada proveedor (sin exponer claves)."""
    with _lock:
        estado = _cargar_estado()
    salida = []
    for proveedor in proveedores_activos():
        ficha = _ficha_estado(estado, proveedor.nombre)
        consultas = int(ficha.get("consultas", 0))
        agotado = bool(ficha.get("agotado", False))
        limite = proveedor.limite_diario
        disponible = not agotado and not (limite > 0 and consultas >= limite)
        salida.append(
            {
                "nombre": proveedor.nombre,
                "modelo": proveedor.modelo,
                "consultas_hoy": consultas,
                "limite_diario": limite,
                "agotado_hoy": agotado,
                "disponible": disponible,
            }
        )
    return salida


# ---------------------------------------------------------------------------
# Consulta con fallback
# ---------------------------------------------------------------------------
def consultar(
    mensajes: list[dict],
    sistema: str | None = None,
    max_tokens: int = 700,
    temperatura: float = 0.6,
) -> dict:
    """Envía los mensajes al primer proveedor disponible.

    `mensajes`: [{"role": "user"|"assistant", "content": "..."}]

    Devuelve {"texto", "proveedor", "modelo"}. Si un proveedor devuelve
    cuota agotada (429 / límite), se marca como agotado y se intenta el
    siguiente de la lista.
    """
    proveedores = proveedores_activos()
    if not proveedores:
        raise SinProveedoresIAError(
            "No hay proveedores de IA configurados. Define al menos una API key "
            "(GEMINI_API_KEY, GROQ_API_KEY, OPENROUTER_API_KEY, MISTRAL_API_KEY "
            "o DEEPSEEK_API_KEY)."
        )

    cuerpo_mensajes = []
    if sistema:
        cuerpo_mensajes.append({"role": "system", "content": sistema})
    cuerpo_mensajes.extend(mensajes)

    errores: list[str] = []

    with _lock:
        estado = _cargar_estado()
        disponibilidad = {
            p.nombre: _ficha_estado(estado, p.nombre) for p in proveedores
        }
        _guardar_estado(estado)

    for proveedor in proveedores:
        ficha = disponibilidad[proveedor.nombre]
        consultas = int(ficha.get("consultas", 0))
        limite = proveedor.limite_diario

        # Se salta si ya se agotó hoy o alcanzó el límite interno.
        if ficha.get("agotado") or (limite > 0 and consultas >= limite):
            continue

        try:
            respuesta = httpx.post(
                f"{proveedor.base_url.rstrip('/')}/chat/completions",
                headers={"Authorization": f"Bearer {proveedor.api_key}"},
                json={
                    "model": proveedor.modelo,
                    "messages": cuerpo_mensajes,
                    "max_tokens": max_tokens,
                    "temperature": temperatura,
                },
                timeout=TIMEOUT_IA,
            )
        except httpx.HTTPError as error:
            errores.append(f"{proveedor.nombre}: {error}")
            continue

        if respuesta.status_code == 200:
            datos = respuesta.json()
            try:
                texto = datos["choices"][0]["message"]["content"]
            except (KeyError, IndexError, TypeError):
                errores.append(f"{proveedor.nombre}: respuesta inesperada")
                continue
            registrar_consulta(proveedor.nombre)
            return {
                "texto": texto.strip(),
                "proveedor": proveedor.nombre,
                "modelo": proveedor.modelo,
            }

        detalle = f"{respuesta.status_code}: {respuesta.text[:200]}"
        if respuesta.status_code == 429 or any(
            senal in detalle.lower() for senal in SENALES_CUOTA
        ):
            # Cuota agotada: se marca el día y se pasa al siguiente.
            marcar_agotado(proveedor.nombre)
            errores.append(f"{proveedor.nombre}: cuota agotada ({detalle})")
            continue

        errores.append(f"{proveedor.nombre}: {detalle}")

    raise SinProveedoresIAError(
        "Todos los proveedores de IA están agotados o fallaron. "
        "Detalles: " + " | ".join(errores[-5:])
    )
