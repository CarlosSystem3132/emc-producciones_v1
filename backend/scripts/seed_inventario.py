"""Semilla de inventario: zonas y stands del plano oficial.

Carga los 52 stands del plano del Polideportivo Héroes de Octubre
(los mismos que renderiza `frontend/src/components/InteractivePlano.tsx`)
con código `ST-01`..`ST-52`, para que el plano interactivo se conecte
a la base de datos.

Uso (desde la carpeta `backend/`):

    python scripts/seed_inventario.py

Idempotente: no duplica zonas ni stands si ya existen.
"""

import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select  # noqa: E402

from app.core.database import SessionLocal  # noqa: E402
from app.models.stand import Stand, Zona  # noqa: E402

# Tarifa oficial: $us 98 / m² (misma que usa el frontend).
PRECIO_POR_M2 = Decimal("98.00")

# (id_plano, sector) — idéntico a STANDS en InteractivePlano.tsx.
SECTORES = [
    (1, "Lateral Este · Sector Norte (Fila 1)"),
    (2, "Lateral Este · Sector Norte (Fila 2)"),
    (3, "Lateral Este · Sector Norte (Fila 3)"),
    (4, "Acceso Norte · Zona Preferencial"),
    (5, "Acceso Norte · Zona Preferencial"),
    (6, "Lateral Oeste · Sector Norte (Fila 1)"),
    (7, "Lateral Oeste · Sector Norte (Fila 2)"),
    (8, "Lateral Oeste · Sector Norte (Fila 3)"),
    (9, "Lateral Oeste · Sector Sur (Fila 1)"),
    (10, "Lateral Oeste · Sector Sur (Fila 2)"),
    (11, "Lateral Oeste · Sector Sur (Fila 3)"),
    (12, "Acceso Sur Principal · Ala Oeste"),
    (13, "Acceso Sur Principal · Ala Este"),
    (14, "Lateral Este · Sector Sur (Fila 3)"),
    (15, "Lateral Este · Sector Sur (Fila 2)"),
    (16, "Lateral Este · Sector Sur (Fila 1)"),
    (17, "Pabellón Central Sur · Col. Este (Fila 1)"),
    (18, "Pabellón Central Sur · Col. Este (Fila 2)"),
    (19, "Pabellón Central Sur · Col. Este (Fila 3)"),
    (20, "Pabellón Central Sur · Col. Este (Fila 4)"),
    (21, "Pabellón Central Sur · Col. Este (Fila 5)"),
    (22, "Pabellón Central Norte · Col. Este (Fila 1)"),
    (23, "Pabellón Central Norte · Col. Este (Fila 2)"),
    (24, "Pabellón Central Norte · Col. Este (Fila 3)"),
    (25, "Pabellón Central Norte · Col. Este (Fila 4)"),
    (26, "Pabellón Central Sur · Columna 2 (Fila 1)"),
    (27, "Pabellón Central Sur · Columna 2 (Fila 2)"),
    (28, "Pabellón Central Sur · Columna 2 (Fila 3)"),
    (29, "Pabellón Central Sur · Columna 2 (Fila 4)"),
    (30, "Pabellón Central Sur · Columna 2 (Fila 5)"),
    (31, "Pabellón Central Norte · Columna 2 (Fila 1)"),
    (32, "Pabellón Central Norte · Columna 2 (Fila 2)"),
    (33, "Pabellón Central Norte · Columna 2 (Fila 3)"),
    (34, "Pabellón Central Norte · Columna 2 (Fila 4)"),
    (35, "Pabellón Central Sur · Columna 3 (Fila 1)"),
    (36, "Pabellón Central Sur · Columna 3 (Fila 2)"),
    (37, "Pabellón Central Sur · Columna 3 (Fila 3)"),
    (38, "Pabellón Central Sur · Columna 3 (Fila 4)"),
    (39, "Pabellón Central Sur · Columna 3 (Fila 5)"),
    (40, "Pabellón Central Norte · Columna 3 (Fila 1)"),
    (41, "Pabellón Central Norte · Columna 3 (Fila 2)"),
    (42, "Pabellón Central Norte · Columna 3 (Fila 3)"),
    (43, "Pabellón Central Norte · Columna 3 (Fila 4)"),
    (44, "Pabellón Central Sur · Col. Oeste (Fila 1)"),
    (45, "Pabellón Central Sur · Col. Oeste (Fila 2)"),
    (46, "Pabellón Central Sur · Col. Oeste (Fila 3)"),
    (47, "Pabellón Central Sur · Col. Oeste (Fila 4)"),
    (48, "Pabellón Central Sur · Col. Oeste (Fila 5)"),
    (49, "Pabellón Central Norte · Col. Oeste (Fila 1)"),
    (50, "Pabellón Central Norte · Col. Oeste (Fila 2)"),
    (51, "Pabellón Central Norte · Col. Oeste (Fila 3)"),
    (52, "Pabellón Central Norte · Col. Oeste (Fila 4)"),
]

# Zona derivada del sector + zona exterior reservada para maquinaria pesada.
ZONA_POR_SECTOR = {
    "Lateral Este": "Lateral Este",
    "Lateral Oeste": "Lateral Oeste",
    "Acceso Norte": "Acceso Norte (Zona Preferencial)",
    "Acceso Sur Principal": "Acceso Sur Principal",
    "Pabellón Central Sur": "Pabellón Central Sur",
    "Pabellón Central Norte": "Pabellón Central Norte",
}

ZONA_EXTERIOR = "Exterior · Maquinaria Pesada"

SUPERFICIE_M2 = Decimal("9")
DIMENSIONES = "3 × 3 m"


def main() -> None:
    db = SessionLocal()
    try:
        existe = db.scalar(select(Stand.id).where(Stand.codigo == "ST-01").limit(1))
        if existe:
            print("El inventario ya fue cargado (existe ST-01); no se duplicó nada.")
            return

        # Zonas interiores.
        zonas: dict[str, Zona] = {}
        for nombre in sorted(set(ZONA_POR_SECTOR.values())):
            zona = Zona(nombre=nombre, tipo="interior")
            db.add(zona)
            zonas[nombre] = zona
        db.flush()

        # Zona exterior para maquinaria pesada (los espacios los crea el
        # administrador según el plano exterior definitivo).
        db.add(
            Zona(
                nombre=ZONA_EXTERIOR,
                tipo="exterior",
                descripcion="Espacios exteriores para maquinaria pesada",
            )
        )

        # Stands del plano.
        for id_plano, sector in SECTORES:
            nombre_zona = ZONA_POR_SECTOR[sector.split("·")[0].strip()]
            db.add(
                Stand(
                    codigo=f"ST-{id_plano:02d}",
                    zona_id=zonas[nombre_zona].id,
                    tipo="stand",
                    dimensiones=DIMENSIONES,
                    precio_base=SUPERFICIE_M2 * PRECIO_POR_M2,
                    descripcion=sector,
                    estado="disponible",
                )
            )

        db.commit()
        print(
            f"Inventario cargado: {len(SECTORES)} stands "
            f"({DIMENSIONES}, $us {SUPERFICIE_M2 * PRECIO_POR_M2} c/u) "
            f"y {len(zonas) + 1} zonas."
        )
    finally:
        db.close()


if __name__ == "__main__":
    main()
