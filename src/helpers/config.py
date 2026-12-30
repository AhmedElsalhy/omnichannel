
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


# Project root directory
BASE_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):

    # Application
    SECRET_KEY: str = Field(min_length=1)
    APP_HOST: str = "127.0.0.1"
    APP_PORT: int = 5000
    FLASK_DEBUG: bool = False
    SESSION_COOKIE_SECURE: bool = False

    # Database
    DATABASE_URL: str = Field(min_length=1)

    # Meta / Messenger
    META_PAGE_ACCESS_TOKEN: str | None = None
    META_PAGE_ID: str | None = None
    META_VERIFY_TOKEN: str | None = None
    META_APP_SECRET: str | None = None

    # WAHA
    WAHA_API_KEY: str | None = None
    WAHA_BASE_URL: str = "http://localhost:3000"
    WAHA_SESSION: str = "default"
    WAHA_NAMESPACE: str = "all"
    WAHA_WEBHOOK_SECRET: str | None = None

    # WAHA Dashboard
    WAHA_DASHBOARD_USERNAME: str = "admin"
    WAHA_DASHBOARD_PASSWORD: str | None = None
    WAHA_DASHBOARD_ENABLED: bool = False

    # WhatsApp Swagger
    WHATSAPP_SWAGGER_USERNAME: str = "admin"
    WHATSAPP_SWAGGER_PASSWORD: str | None = None
    WHATSAPP_SWAGGER_ENABLED: bool = False

    # WhatsApp configuration
    WHATSAPP_DEFAULT_ENGINE: str = "WEBJS"
    WHATSAPP_FILES_LIFETIME: int = 0
    WHATSAPP_FILES_FOLDER: str = "/app/.media"

    # WAHA logging
    WAHA_LOG_FORMAT: str = "JSON"
    WAHA_LOG_LEVEL: str = "info"
    WAHA_PRINT_QR: bool = False
    WAHA_MEDIA_STORAGE: str = "LOCAL"

    # Optional chat configuration
    WAHA_CHAT_ID: str | None = None

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
