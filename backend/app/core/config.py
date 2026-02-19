from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/compliance_ops"
    )
    database_url_sync: str = Field(
        default="postgresql://postgres:postgres@localhost:5432/compliance_ops"
    )

    # JWT
    secret_key: str = Field(default="super-secret-key-change-me")
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    # DuckDB
    duckdb_path: str = "/home/engine/project/backend/data/analytics.duckdb"

    # AI
    openai_api_key: str = ""
    groq_api_key: str = ""

    # SMTP
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""

    # App
    debug: bool = True
    cors_origins: List[str] = ["http://localhost:5173", "http://localhost:3000"]


@lru_cache()
def get_settings() -> Settings:
    return Settings()
