from functools import lru_cache
from pathlib import Path
import re
from urllib.parse import quote, unquote
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "NIRVIKAR Backend"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"
    DEBUG: bool = True

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,https://localhost,capacitor://localhost"

    # Supabase / PostgreSQL
    SUPABASE_URL: str = ""
    SUPABASE_KEY: str = ""
    SUPABASE_DB_URL: str = ""
    DATABASE_ENABLED: bool = True

    # Google Gemini
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"

    # Sarvam AI
    SARVAM_API_KEY: str = ""
    SARVAM_BASE_URL: str = "https://api.sarvam.ai"
    SARVAM_STT_MODEL: str = "saaras:v4"
    SARVAM_TTS_MODEL: str = "bulbul:v3"
    SARVAM_TTS_SPEAKER: str = "shubh"
    SARVAM_TRANSLATE_MODEL: str = "mayura:v1"

    # Open Food Facts
    OPENFOODFACTS_BASE_URL: str = "https://world.openfoodfacts.org"
    OPENFOODFACTS_SEARCH_URL: str = "https://search.openfoodfacts.org/search"
    OPENFOODFACTS_USER_AGENT: str = "NIRVIKAR/1.0 (https://nirvikar.app; contact@nirvikar.app)"

    # Optional locally cached Trustified reports
    TRUSTIFIED_DATA_PATH: str = str(
        Path(__file__).resolve().parents[2] / "data" / "trustified_products.json"
    )

    # Explicit development mock mode when external keys are unavailable
    ENABLE_MOCK_FALLBACK: bool = False

    # Uploads
    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_SIZE_MB: int = 10
    # Development-only personas for exercising the rescue workflow without account auth.
    FOOD_RESCUE_DEMO_MODE: bool = False

    @property
    def cors_origins_list(self) -> List[str]:
        origins = [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]
        return origins or ["*"]

    @property
    def upload_path(self) -> Path:
        path = Path(self.UPLOAD_DIR)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def async_database_url(self) -> str:
        if not self.DATABASE_ENABLED:
            return ""
        url = self.SUPABASE_DB_URL.strip()
        if not url:
            return ""
        # Supabase pooler passwords sometimes contain reserved URL characters
        # (notably @). Repair an unescaped password while keeping the host intact.
        pooler_host = re.search(r"aws-[^/:@]+\.pooler\.supabase\.com", url)
        if pooler_host and "://" in url:
            scheme, authority = url.split("://", 1)
            host_start = authority.find(pooler_host.group(0))
            prefix = authority[:host_start]
            if prefix.endswith("@") and "@" in prefix[:-1]:
                credentials = prefix[:-1]
                username, separator, password = credentials.partition(":")
                if separator:
                    safe_password = quote(unquote(password), safe="")
                    url = f"{scheme}://{username}:{safe_password}@{authority[host_start:]}"
        if url.startswith("postgres://"):
            return "postgresql+asyncpg://" + url[len("postgres://") :]
        if url.startswith("postgresql://"):
            return "postgresql+asyncpg://" + url[len("postgresql://") :]
        return url


@lru_cache
def get_settings() -> Settings:
    return Settings()
