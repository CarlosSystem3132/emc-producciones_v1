"""Endpoints de salud del servicio y de la base de datos."""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import get_db

router = APIRouter()


@router.get("/", summary="Estado del servicio")
def estado_servicio() -> dict[str, str]:
    """Verificación básica del servicio."""
    return {"estado": "ok"}


@router.get("/db", summary="Estado de la base de datos")
def estado_db(db: Session = Depends(get_db)) -> dict[str, str]:
    """Verifica la conexión a PostgreSQL."""
    db.execute(text("SELECT 1"))
    return {"base_de_datos": "ok"}
