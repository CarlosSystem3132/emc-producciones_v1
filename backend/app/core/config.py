"""Configuración central de la aplicación.

Todas las variables sensibles se leen desde el entorno (.env).
Nunca almacenar secretos en el código.
"""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración cargada desde variables de entorno."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Aplicación
    app_nombre: str = "EMC Producciones API"
    entorno: str = Field(default="desarrollo", alias="ENVIRONMENT")
    api_v1_prefix: str = "/api/v1"
    debug: bool = False

    # Base de datos
    database_url: str = Field(
        default="postgresql://emc_user:cambiar_esta_contraseña@localhost:5432/emc_producciones",
        alias="DATABASE_URL",
    )

    # Autenticación
    jwt_secret: str = Field(default="cambiar-este-secreto", alias="JWT_SECRET")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    access_token_expire_minutes: int = Field(
        default=60, alias="ACCESS_TOKEN_EXPIRE_MINUTES"
    )

    # CORS (orígenes del frontend, separados por coma)
    cors_origins_raw: str = Field(
        default="http://localhost:4321,http://localhost:8000",
        alias="CORS_ORIGINS",
    )

    # Integraciones (se habilitan en fases posteriores)
    deepseek_api_key: str = Field(default="", alias="DEEPSEEK_API_KEY")
    deepseek_base_url: str = Field(
        default="https://api.deepseek.com", alias="DEEPSEEK_BASE_URL"
    )
    deepseek_model: str = Field(default="deepseek-chat", alias="DEEPSEEK_MODEL")

    # ------------------------------------------------------------------
    # IA multi-proveedor: fallback automático por cuota diaria.
    # El orden define la prioridad; solo se activan los proveedores con
    # API key configurada. Cuando uno se agota (429 / cuota), pasa al
    # siguiente automáticamente.
    # ------------------------------------------------------------------
    ia_orden: str = Field(
        default="gemini,groq,openrouter,mistral,deepseek", alias="IA_ORDEN"
    )
    # Límite diario propio por proveedor (0 = sin límite interno; el
    # límite real lo impone el plan gratuito del proveedor).
    ia_limite_diario: int = Field(default=0, alias="IA_LIMITE_DIARIO")

    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    groq_api_key: str = Field(default="", alias="GROQ_API_KEY")
    openrouter_api_key: str = Field(default="", alias="OPENROUTER_API_KEY")
    mistral_api_key: str = Field(default="", alias="MISTRAL_API_KEY")

    # Proveedores de búsqueda para la prospección (Agente 2).
    # Ver instrucciones en app/services/prospeccion_service.py.
    serpapi_api_key: str = Field(default="", alias="SERPAPI_API_KEY")
    google_places_api_key: str = Field(
        default="", alias="GOOGLE_PLACES_API_KEY"
    )
    tavily_api_key: str = Field(default="", alias="TAVILY_API_KEY")

    ia_modelo_gemini: str = Field(
        default="gemini-2.0-flash", alias="IA_MODELO_GEMINI"
    )
    ia_modelo_groq: str = Field(
        default="llama-3.3-70b-versatile", alias="IA_MODELO_GROQ"
    )
    ia_modelo_openrouter: str = Field(
        default="deepseek/deepseek-chat-v3-0324:free", alias="IA_MODELO_OPENROUTER"
    )
    ia_modelo_mistral: str = Field(
        default="mistral-small-latest", alias="IA_MODELO_MISTRAL"
    )

    gmail_client_id: str = Field(default="", alias="GMAIL_CLIENT_ID")
    gmail_client_secret: str = Field(default="", alias="GMAIL_CLIENT_SECRET")
    gmail_refresh_token: str = Field(default="", alias="GMAIL_REFRESH_TOKEN")

    whatsapp_token: str = Field(default="", alias="WHATSAPP_TOKEN")
    whatsapp_phone_number_id: str = Field(default="", alias="WHATSAPP_PHONE_NUMBER_ID")
    whatsapp_verify_token: str = Field(default="", alias="WHATSAPP_VERIFY_TOKEN")

    n8n_webhook_url: str = Field(
        default="http://localhost:5678/", alias="N8N_WEBHOOK_URL"
    )
    # Webhook de n8n para el envío de comunicaciones (vacío = sin envío real).
    n8n_webhook_comunicacion: str = Field(
        default="", alias="N8N_WEBHOOK_COMUNICACION"
    )
    # Token compartido para el webhook de callback de n8n (opcional).
    callback_token: str = Field(default="", alias="CALLBACK_TOKEN")

    # Almacenamiento local de documentos generados (PDF).
    storage_dir: str = Field(default="./storage", alias="STORAGE_DIR")

    # Control de frecuencia: mínimo de horas entre comunicaciones al
    # mismo destino por el mismo canal.
    min_horas_entre_envios: int = Field(default=24, alias="MIN_HORAS_ENTRE_ENVIOS")

    @property
    def cors_origins(self) -> list[str]:
        """Lista de orígenes CORS permitidos."""
        return [o.strip() for o in self.cors_origins_raw.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    """Devuelve la instancia única de configuración."""
    return Settings()


settings = get_settings()
