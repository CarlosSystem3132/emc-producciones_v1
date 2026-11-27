"""Router raíz de la API v1.

Cada módulo (empresas, leads, stands, reservas, etc.) se agregará aquí
conforme avancen las fases del plan de desarrollo.
"""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    actividades,
    agentes,
    auth,
    campanas,
    comunicaciones,
    empresas,
    faq,
    health,
    ia,
    inventario,
    leads,
    notificaciones,
    perfil,
    plantillas,
    publico,
    reservas,
    usuarios,
)

api_router = APIRouter()
api_router.include_router(health.router, prefix="/salud", tags=["salud"])
api_router.include_router(auth.router, prefix="/auth", tags=["autenticación"])
api_router.include_router(usuarios.router, prefix="/usuarios", tags=["usuarios"])
api_router.include_router(perfil.router, prefix="/perfil", tags=["perfil"])
api_router.include_router(empresas.router, prefix="/empresas", tags=["empresas"])
api_router.include_router(leads.router, prefix="/leads", tags=["leads"])
api_router.include_router(actividades.router, prefix="/actividades", tags=["actividades"])
api_router.include_router(inventario.router, prefix="/inventario", tags=["inventario"])
api_router.include_router(reservas.router, prefix="/reservas", tags=["reservas"])
api_router.include_router(notificaciones.router, prefix="/notificaciones", tags=["notificaciones"])
api_router.include_router(plantillas.router, prefix="/plantillas", tags=["plantillas"])
api_router.include_router(comunicaciones.router, prefix="/comunicaciones", tags=["comunicaciones"])
api_router.include_router(campanas.router, prefix="/campanas", tags=["campañas"])
api_router.include_router(faq.router, prefix="/faq", tags=["preguntas frecuentes"])
api_router.include_router(ia.router, prefix="/ia", tags=["inteligencia artificial"])
api_router.include_router(agentes.router, prefix="/agentes-ia", tags=["agentes de IA"])
api_router.include_router(publico.router, prefix="/publico", tags=["público"])
