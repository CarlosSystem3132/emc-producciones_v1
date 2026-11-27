"""Lector de archivos de base de clientes (Excel .xlsx / CSV).

Convierte el archivo subido en filas normalizadas con claves canónicas
(`razon_social`, `contacto_email`, ...) independientemente de los títulos
exactos que use la planilla del cliente.

Solo lectura de datos: la lógica de duplicados y creación vive en
`empresa_service`.
"""

import csv
import io
import unicodedata

# Clave canónica -> títulos aceptados en la planilla (normalizados).
TITULOS = {
    "razon_social": {
        "razon social",
        "razon_social",
        "razón social",
        "razon",
        "empresa",
        "nombre empresa",
        "nombre de la empresa",
        "razon social empresa",
    },
    "nombre_comercial": {
        "nombre comercial",
        "nombre_comercial",
        "comercial",
        "nombre",
    },
    "rubro": {"rubro", "sector", "categoria", "industria", "giro"},
    "ciudad": {"ciudad", "localidad", "municipio"},
    "pais": {"pais", "país"},
    "sitio_web": {"sitio web", "web", "pagina web", "sitio_web", "www", "website"},
    "contacto_nombre": {
        "contacto",
        "nombre contacto",
        "persona contacto",
        "representante",
        "responsable",
    },
    "contacto_cargo": {"cargo", "puesto", "rol"},
    "contacto_email": {"email", "correo", "mail", "e mail", "correo electronico"},
    "contacto_whatsapp": {
        "whatsapp",
        "celular",
        "movil",
        "telefono movil",
        "wsp",
        "wa",
    },
    "contacto_telefono": {"telefono", "fono", "telefono fijo", "tel"},
}


def _normalizar_texto(texto: str) -> str:
    """Minúsculas, sin acentos, espacios colapsados."""
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = texto.lower().strip()
    return " ".join(texto.split())


def _normalizar_titulos(titulos: list) -> dict[str, str]:
    """Mapea cada título de columna a su clave canónica (si se conoce)."""
    mapeo: dict[str, str] = {}
    for indice, titulo in enumerate(titulos):
        if titulo is None:
            continue
        normalizado = _normalizar_texto(str(titulo))
        for clave, alternativas in TITULOS.items():
            if normalizado in alternativas and clave not in mapeo.values():
                mapeo[str(indice)] = clave
                break
    return mapeo


def _limpiar_valor(valor) -> str | None:
    if valor is None:
        return None
    texto = str(valor).strip()
    return texto or None


def _convertir_filas(titulos: list, filas: list[list]) -> list[dict]:
    mapeo = _normalizar_titulos(titulos)
    resultado: list[dict] = []
    for valores in filas:
        fila: dict[str, str | None] = {}
        for indice_texto, clave in mapeo.items():
            indice = int(indice_texto)
            if indice < len(valores):
                fila[clave] = _limpiar_valor(valores[indice])
        # Ignora filas completamente vacías.
        if any(fila.values()):
            resultado.append(fila)
    return resultado


def leer_csv(contenido: bytes) -> list[dict]:
    """Lee un CSV (UTF-8 o Latin-1) y devuelve filas normalizadas."""
    texto = None
    for codificacion in ("utf-8-sig", "latin-1"):
        try:
            texto = contenido.decode(codificacion)
            break
        except UnicodeDecodeError:
            continue
    if texto is None:
        raise ValueError("No se pudo decodificar el archivo CSV")

    lineas = list(csv.reader(io.StringIO(texto)))
    if not lineas:
        return []
    return _convertir_filas(lineas[0], lineas[1:])


def leer_xlsx(contenido: bytes) -> list[dict]:
    """Lee la primera hoja de un Excel y devuelve filas normalizadas."""
    try:
        from openpyxl import load_workbook
    except ImportError as error:  # pragma: no cover
        raise ValueError(
            "Falta la dependencia openpyxl para leer archivos .xlsx"
        ) from error

    libro = load_workbook(io.BytesIO(contenido), read_only=True, data_only=True)
    hoja = libro.active
    filas = list(hoja.iter_rows(values_only=True))
    libro.close()
    if not filas:
        return []
    return _convertir_filas(list(filas[0]), [list(f) for f in filas[1:]])


def leer_archivo(nombre_archivo: str, contenido: bytes) -> list[dict]:
    """Lee un archivo .xlsx, .xls o .csv y devuelve filas normalizadas."""
    nombre = (nombre_archivo or "").lower()
    if nombre.endswith(".csv"):
        return leer_csv(contenido)
    if nombre.endswith((".xlsx", ".xlsm")):
        return leer_xlsx(contenido)
    if nombre.endswith(".xls"):
        raise ValueError(
            "El formato .xls (Excel antiguo) no está soportado; "
            "guarda el archivo como .xlsx o .csv"
        )
    raise ValueError("Formato no soportado. Usa .xlsx o .csv")
