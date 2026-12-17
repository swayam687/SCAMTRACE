"""Configuration settings for SCAMTRACE loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"

load_dotenv(ROOT_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    """Application settings resolved from environment variables."""

    app_env: str = os.getenv("APP_ENV", "development")
    param2_api_url: str = os.getenv("PARAM2_API_URL", "")
    param2_api_key: str = os.getenv("PARAM2_API_KEY", "")
    param2_model: str = os.getenv("PARAM2_MODEL", "param2-embedding")
    param2_dimensions: int = int(os.getenv("PARAM2_EMBEDDING_DIMENSIONS", "1024"))
    param2_timeout: float = float(os.getenv("PARAM2_TIMEOUT_SECONDS", "30.0"))
    database_url: str = os.getenv("DATABASE_URL", f"sqlite:///{ROOT_DIR / 'scamtrace.db'}")
    allowed_origins: tuple[str, ...] = tuple(
        origin.strip()
        for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
        if origin.strip() and origin.strip() != "*"
    )
    analyze_rate_limit: int = int(os.getenv("ANALYZE_RATE_LIMIT_PER_MIN", "20"))
    analyze_rate_window_seconds: int = int(os.getenv("ANALYZE_RATE_WINDOW_SECONDS", "60"))


settings = Settings()
