"""Application configuration, loaded from environment variables / `.env`."""

from functools import lru_cache
from pathlib import Path
from typing import Annotated
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Typed runtime settings. Every field maps to an upper-case env var."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- Application -------------------------------------------------------
    app_name: str = "TASI Tracker API"
    environment: str = Field(default="development", description="development | production | test")
    log_level: str = "INFO"
    api_prefix: str = "/api/v1"
    # Accepts a JSON list (["https://a.app"]) or a comma-separated string (https://a.app,https://b.app).
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:3000"]
    )

    # --- Database ----------------------------------------------------------
    # When DATABASE_URL is empty or PostgreSQL is unreachable at startup,
    # the app automatically falls back to the local SQLite database below.
    database_url: str = ""
    sqlite_url: str = f"sqlite+aiosqlite:///{BASE_DIR / 'tasi.db'}"
    database_connect_timeout_seconds: float = 5.0

    # --- Redis -------------------------------------------------------------
    redis_url: str = "redis://localhost:6379/0"
    cache_ttl_trading_seconds: int = 300  # Sun-Thu 10:00-15:00 Asia/Riyadh
    cache_ttl_off_hours_seconds: int = 3600

    # --- Market data -------------------------------------------------------
    history_period: str = "1y"
    fetch_concurrency: int = 4
    rate_limit_cooldown_seconds: int = 300
    fundamentals_ttl_seconds: int = 21600

    # --- Analytics & alerts -----------------------------------------------
    sma_short_window: int = 20
    sma_long_window: int = 50
    rsi_period: int = 14
    volume_avg_window: int = 30
    volume_spike_ratio: float = 2.0
    rsi_overbought: float = 70.0
    rsi_oversold: float = 30.0

    # --- Background scanner -----------------------------------------------
    scanner_enabled: bool = True
    scanner_interval_seconds: int = 900
    seed_on_startup: bool = True

    # --- Telegram (optional) ----------------------------------------------
    telegram_bot_token: str | None = None
    telegram_chat_id: str | None = None

    @field_validator("telegram_bot_token", "telegram_chat_id", mode="before")
    @classmethod
    def _blank_to_none(cls, value: str | None) -> str | None:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        if isinstance(value, str):
            text = value.strip()
            if text.startswith("["):
                import json

                return json.loads(text)
            return [part.strip().rstrip("/") for part in text.split(",") if part.strip()]
        return value

    @field_validator("database_url", mode="before")
    @classmethod
    def _normalize_database_url(cls, value: object) -> object:
        """Accept the plain URLs that hosted Postgres providers hand out.

        Render, Neon and Supabase give ``postgres://`` or ``postgresql://`` URLs,
        sometimes with ``sslmode=require``. SQLAlchemy's asyncpg driver needs the
        ``postgresql+asyncpg://`` scheme and an ``ssl`` query parameter instead.
        """
        if not isinstance(value, str) or not value.strip():
            return value
        url = value.strip()
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                url = "postgresql+asyncpg://" + url[len(prefix) :]
                break
        if url.startswith("postgresql+asyncpg://"):
            parts = urlsplit(url)
            query = []
            for key, val in parse_qsl(parts.query, keep_blank_values=True):
                if key == "sslmode":
                    query.append(("ssl", val))
                elif key in {"channel_binding"}:
                    continue
                else:
                    query.append((key, val))
            url = urlunsplit(parts._replace(query=urlencode(query)))
        return url

    @property
    def telegram_enabled(self) -> bool:
        return bool(self.telegram_bot_token and self.telegram_chat_id)

    @property
    def uses_postgres(self) -> bool:
        return self.database_url.startswith("postgresql")


@lru_cache
def get_settings() -> Settings:
    """Return a process-wide cached Settings instance."""
    return Settings()
