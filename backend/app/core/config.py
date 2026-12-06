from __future__ import annotations

from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed configuration for the Batch 02 application scaffold."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "MemoryMesh"
    app_version: str = "0.1.0"
    app_env: str = "development"
    api_prefix: str = "/api/v1"
    backend_host: str = "127.0.0.1"
    backend_port: int = Field(default=8000, ge=1, le=65535)
    frontend_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"]
    )
    database_url: str = "sqlite:///./data/memorymesh.db"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    nli_model: str = "cross-encoder/nli-deberta-v3-small"
    nli_revision: str = "fa2804872c3b4bd748f38c0185cc85775361e735"
    model_cache_dir: str = "model_cache"
    model_device: str = "cpu"
    log_level: str = "INFO"
    local_review_token: str | None = None


    @field_validator("api_prefix")
    @classmethod
    def validate_prefix(cls, value: str) -> str:
        if not value.startswith("/") or value == "/":
            raise ValueError("API_PREFIX must start with '/' and cannot be '/'.")
        return value.rstrip("/")

    @field_validator("frontend_origins", mode="before")
    @classmethod
    def parse_origins(cls, value: object) -> list[str]:
        if isinstance(value, str):
            origins = [item.strip().rstrip("/") for item in value.split(",") if item.strip()]
        elif isinstance(value, list):
            origins = [str(item).strip().rstrip("/") for item in value if str(item).strip()]
        else:
            raise ValueError("FRONTEND_ORIGINS must be a comma-separated string or list.")
        if not origins or any(not origin.startswith(("http://", "https://")) for origin in origins):
            raise ValueError("FRONTEND_ORIGINS must contain one or more HTTP(S) origins.")
        return origins


@lru_cache
def get_settings() -> Settings:
    return Settings()
