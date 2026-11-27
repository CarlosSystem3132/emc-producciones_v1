"""Prospección de empresas en la web, redes sociales y Google Maps
(Agente 2).

═══════════════════════════════════════════════════════════════════════
INSTRUCCIONES DE INTEGRACIÓN (proveedores de búsqueda)
═══════════════════════════════════════════════════════════════════════

Este módulo funciona en dos modos:

1. MODO BÚSQUEDA (automático): requiere una API key de un proveedor de
   búsqueda. Se define en `.env` (cualquiera de estas):

   - `SERPAPI_API_KEY`  → búsqueda web vía SerpAPI (https://serpapi.com).
     Plan gratuito: 100 búsquedas/mes. Incluye resultados de Google Maps
     con el parámetro `engine=google_maps`.
   - `GOOGLE_PLACES_API_KEY` → Google Maps oficial (Google Cloud Platform
     → habilitar "Places API"). Tiene nivel gratuito mensual.
   - `TAVILY_API_KEY` → búsqueda web semántica (https://tavily.com),
     plan gratuito disponible.

   Con cualquiera configurada, `buscar_empresas()` consulta el proveedor,
   extrae nombre / correo / teléfono de los resultados (los demás campos
   quedan vacíos si no se encuentran) y devuelve las empresas listas para
   registrar.

2. MODO ASISTIDO (sin API key): el Agente 2 genera el PLAN DE BÚSQUEDA
   (consultas y fuentes recomendadas) y el equipo registra los hallazgos
   con `POST /api/v1/empresas/importar` (Excel/CSV). El flujo de registro,
   validación de duplicados y distribución equitativa es el mismo.

Para agregar otro proveedor: crea una función `buscar_<proveedor>()` que
devuelva `list[EmpresaProspeccion]` y añádela al final de `buscar_empresas`.
═══════════════════════════════════════════════════════════════════════
"""

import re

import httpx

from app.core.config import settings
from app.schemas.agente import EmpresaProspeccion

# Expresiones regulares para extraer datos de contacto de los resultados.
PATRON_EMAIL = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
PATRON_TELEFONO = re.compile(r"(?:\+?591[\s-]?)?[67][0-9]{3}[\s-]?[0-9]{3,4}")

TIMEOUT_BUSQUEDA = 20.0


class SinProveedorBusquedaError(Exception):
    """No hay API key de búsqueda configurada (usar modo asistido)."""


def proveedor_disponible() -> str | None:
    """Nombre del proveedor de búsqueda con API key configurada."""
    if settings.serpapi_api_key:
        return "serpapi"
    if settings.google_places_api_key:
        return "google_places"
    if settings.tavily_api_key:
        return "tavily"
    return None


def _extraer_contactos(*textos: str) -> tuple[str | None, str | None, str | None]:
    """Extrae (correo, teléfono, whatsapp) de textos libres."""
    correo = None
    telefono = None
    for texto in textos:
        if not texto:
            continue
        if not correo:
            encontrado = PATRON_EMAIL.search(texto)
            if encontrado:
                correo = encontrado.group(0).lower()
        if not telefono:
            encontrado = PATRON_TELEFONO.search(texto)
            if encontrado:
                telefono = encontrado.group(0).strip()
    # Por convención comercial, el primer teléfono se usa como WhatsApp.
    return correo, telefono, telefono


# ---------------------------------------------------------------------------
# Proveedores de búsqueda (integraciones)
# ---------------------------------------------------------------------------
def buscar_serpapi(consulta: str, cantidad: int) -> list[EmpresaProspeccion]:
    """Búsqueda web + Google Maps vía SerpAPI.

    Docs: https://serpapi.com/search-api
    """
    empresas: list[EmpresaProspeccion] = []

    # 1) Búsqueda web general (sitios, directorios, redes sociales).
    respuesta = httpx.get(
        "https://serpapi.com/search.json",
        params={
            "q": consulta,
            "api_key": settings.serpapi_api_key,
            "num": min(cantidad, 20),
            "gl": "bo",
            "hl": "es",
        },
        timeout=TIMEOUT_BUSQUEDA,
    )
    respuesta.raise_for_status()
    resultados = respuesta.json().get("organic_results", [])

    for item in resultados[:cantidad]:
        textos = " ".join(
            str(item.get(campo, "")) for campo in ("title", "snippet", "link")
        )
        correo, telefono, whatsapp = _extraer_contactos(textos)
        empresas.append(
            EmpresaProspeccion(
                nombre=str(item.get("title", "")).split(" - ")[0].strip()[:255]
                or "Empresa sin nombre",
                correo=correo,
                whatsapp=whatsapp,
                telefono=telefono,
                sitio_web=item.get("link"),
                origen="prospeccion",
            )
        )

    # 2) Google Maps (engine google_maps) para teléfonos y direcciones.
    try:
        respuesta_mapas = httpx.get(
            "https://serpapi.com/search.json",
            params={
                "engine": "google_maps",
                "q": consulta,
                "api_key": settings.serpapi_api_key,
                "hl": "es",
            },
            timeout=TIMEOUT_BUSQUEDA,
        )
        respuesta_mapas.raise_for_status()
        for item in respuesta_mapas.json().get("local_results", [])[:cantidad]:
            nombre = item.get("title")
            if not nombre:
                continue
            telefono = item.get("phone")
            empresas.append(
                EmpresaProspeccion(
                    nombre=str(nombre)[:255],
                    telefono=telefono,
                    whatsapp=telefono,
                    ciudad=item.get("address"),
                    sitio_web=item.get("website"),
                    origen="prospeccion",
                )
            )
    except httpx.HTTPError:
        pass  # la búsqueda web es suficiente

    return empresas


def buscar_google_places(consulta: str, cantidad: int) -> list[EmpresaProspeccion]:
    """Búsqueda en Google Maps vía Places API (Text Search).

    Requiere habilitar "Places API" en Google Cloud Console.
    Docs: https://developers.google.com/maps/documentation/places/web-service
    """
    respuesta = httpx.post(
        "https://places.googleapis.com/v1/places:searchText",
        headers={
            "X-Goog-Api-Key": settings.google_places_api_key,
            "X-Goog-FieldMask": (
                "places.displayName,places.formattedAddress,"
                "places.nationalPhoneNumber,places.internationalPhoneNumber,"
                "places.websiteUri"
            ),
        },
        json={"textQuery": consulta, "languageCode": "es", "maxResultCount": min(cantidad, 20)},
        timeout=TIMEOUT_BUSQUEDA,
    )
    respuesta.raise_for_status()
    lugares = respuesta.json().get("places", [])

    empresas = []
    for lugar in lugares[:cantidad]:
        telefono = (
            lugar.get("internationalPhoneNumber")
            or lugar.get("nationalPhoneNumber")
        )
        empresas.append(
            EmpresaProspeccion(
                nombre=lugar.get("displayName", {}).get("text", "Empresa sin nombre")[:255],
                telefono=telefono,
                whatsapp=telefono,
                ciudad=lugar.get("formattedAddress"),
                sitio_web=lugar.get("websiteUri"),
                origen="prospeccion",
            )
        )
    return empresas


def buscar_tavily(consulta: str, cantidad: int) -> list[EmpresaProspeccion]:
    """Búsqueda web semántica vía Tavily. Docs: https://docs.tavily.com"""
    respuesta = httpx.post(
        "https://api.tavily.com/search",
        json={
            "api_key": settings.tavily_api_key,
            "query": consulta,
            "max_results": min(cantidad, 20),
            "search_depth": "basic",
        },
        timeout=TIMEOUT_BUSQUEDA,
    )
    respuesta.raise_for_status()
    resultados = respuesta.json().get("results", [])

    empresas = []
    for item in resultados[:cantidad]:
        textos = f"{item.get('title', '')} {item.get('content', '')} {item.get('url', '')}"
        correo, telefono, whatsapp = _extraer_contactos(textos)
        empresas.append(
            EmpresaProspeccion(
                nombre=str(item.get("title", "Empresa sin nombre")).split(" - ")[0][:255],
                correo=correo,
                whatsapp=whatsapp,
                telefono=telefono,
                sitio_web=item.get("url"),
                origen="prospeccion",
            )
        )
    return empresas


# ---------------------------------------------------------------------------
# Punto de entrada
# ---------------------------------------------------------------------------
def buscar_empresas(consulta: str, cantidad: int) -> tuple[str, list[EmpresaProspeccion]]:
    """Busca empresas con el proveedor disponible.

    Devuelve (modo, empresas). Modo `busqueda` si hay proveedor; si no,
    lanza `SinProveedorBusquedaError` (el agente genera el plan de
    búsqueda en modo asistido).
    """
    proveedor = proveedor_disponible()
    if proveedor == "serpapi":
        return "busqueda", buscar_serpapi(consulta, cantidad)
    if proveedor == "google_places":
        return "busqueda", buscar_google_places(consulta, cantidad)
    if proveedor == "tavily":
        return "busqueda", buscar_tavily(consulta, cantidad)

    raise SinProveedorBusquedaError(
        "Sin proveedor de búsqueda: configura SERPAPI_API_KEY, "
        "GOOGLE_PLACES_API_KEY o TAVILY_API_KEY en .env (ver instrucciones "
        "en app/services/prospeccion_service.py)"
    )
