"""
Central configuration for CemGuard AI.

Everything here can be overridden with environment variables (or a `.env`
file in the backend/ folder). See `.env.example` for the full list.

Swapping storage is intentionally a one-line change:
  - local dev (default): sqlite:///./data/cemguard.db
  - production (Neon/any Postgres): postgresql+psycopg2://user:pass@host/db

No other file needs to change when you switch — that's the same "swap the
data source without touching the app" idea the spec asks for with the
sensor simulator, just applied to storage too.
"""
from __future__ import annotations

import os
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- App ---
    APP_NAME: str = "CemGuard AI"
    ENVIRONMENT: str = "development"

    # --- Database ---
    # Default: zero-config local SQLite file. Point this at Neon/any
    # Postgres URL in production (add `?sslmode=require` for Neon).
    DATABASE_URL: str = "sqlite:///./data/cemguard.db"

    # --- CORS ---
    # Comma separated list of allowed origins for the frontend.
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    # --- Simulation ---
    SIMULATION_TICK_SECONDS: float = 3.0
    AUTO_START_SIMULATION: bool = True

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.DATABASE_URL.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

# Make sure the local sqlite data directory exists before the engine tries
# to open a file there.
if settings.is_sqlite:
    db_path = settings.DATABASE_URL.replace("sqlite:///", "")
    db_dir = os.path.dirname(db_path)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
