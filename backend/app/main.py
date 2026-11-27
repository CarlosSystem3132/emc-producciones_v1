"""Punto de entrada de la API EMC Producciones (FastAPI)."""

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import settings

logger = logging.getLogger("emc.api")

# Intervalo de la liberación automática de reservas expiradas (segundos).
INTERVALO_LIBERACION = 60


async def _liberador_de_reservas() -> None:
    """Tarea de fondo: libera los bloqueos de stand vencidos.

    Se ejecuta aunque ningún usuario use la API (regla de `docs/06`:
    la liberación automática corre aunque el usuario cierre el navegador).
    """
    # Importación diferida para evitar ciclos en el arranque.
    from app.core.database import SessionLocal
    from app.services import reserva_service

    while True:
        try:
            await asyncio.sleep(INTERVALO_LIBERACION)
            db = SessionLocal()
            try:
                liberadas = reserva_service.liberar_expiradas(db)
                if liberadas:
                    logger.info("Reservas liberadas por expiración: %s", liberadas)
            finally:
                db.close()
        except asyncio.CancelledError:
            raise
        except Exception:  # no tumbar el bucle por errores puntuales
            logger.exception("Error en la liberación automática de reservas")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gestiona el ciclo de vida: storage y tarea de fondo."""
    # Directorio de documentos generados (propuestas PDF).
    import os

    os.makedirs(settings.storage_dir, exist_ok=True)

    tarea = asyncio.create_task(_liberador_de_reservas())
    yield
    tarea.cancel()


app = FastAPI(
    title="EMC Producciones — API",
    description=(
        "API de la plataforma comercial de la Expo Inmobiliaria y Construcción "
        "EMC El Alto 2027."
    ),
    version="0.3.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Orígenes permitidos para el frontend Astro.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.api_v1_prefix)


@app.get("/", tags=["salud"])
def raiz() -> dict[str, str]:
    """Endpoint raíz informativo."""
    return {"servicio": "emc-producciones-api", "estado": "ok"}
