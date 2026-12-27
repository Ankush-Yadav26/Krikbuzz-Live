from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
ROOT_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(ROOT_DIR / ".env"), str(BACKEND_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "Krikbuzz Live"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    DATABASE_URL: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/krikbuzz_live"

    JWT_SECRET: str = "dev-insecure-change-me-in-production-min-32-chars"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 1440

    ADMIN_NAME: str = "Krikbuzz Admin"
    ADMIN_EMAIL: str = "admin@krikbuzz.live"
    ADMIN_PASSWORD: str = ""

    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "qwen/qwen3.8-27b"
    GROQ_BASE_URL: str = "https://api.groq.com/openai/v1"
    GROQ_TIMEOUT_SECONDS: float = 12.0
    MODERATION_FAIL_MODE: str = "fail_closed"

    DEMO_MATCH_ID: str = "demo"
    SIMULATOR_INTERVAL_SECONDS: float = 3.0
    SIMULATOR_AUTO_START: bool = True
    SIMULATOR_OVERS_PER_INNINGS: int = 20

    CHAT_RATE_LIMIT_MAX: int = 5
    CHAT_RATE_LIMIT_WINDOW_SECONDS: float = 10.0

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def groq_configured(self) -> bool:
        return bool(self.GROQ_API_KEY and self.GROQ_API_KEY.strip())


settings = Settings()

