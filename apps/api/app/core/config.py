"""애플리케이션 설정."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

API_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = API_DIR / "data"

DEFAULT_ENCRYPTION_KEY = "dev-only-change-me"
DEFAULT_ADMIN_API_KEY = "dev-admin-key"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="APP_",
        env_file=API_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: str = "development"
    api_v1_prefix: str = "/api/v1"
    database_url: str = f"sqlite:///{(DATA_DIR / 'app.db').as_posix()}"
    encryption_key: str = DEFAULT_ENCRYPTION_KEY
    admin_api_key: str = DEFAULT_ADMIN_API_KEY
    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:3000"]
    )
    rules_dir: Path = DATA_DIR / "rules"
    sources_file: Path = DATA_DIR / "sources.json"

    @property
    def is_production(self) -> bool:
        return self.environment.lower() in {"production", "prod"}

    def validate_for_environment(self) -> None:
        if not self.is_production:
            return
        if self.encryption_key == DEFAULT_ENCRYPTION_KEY:
            raise RuntimeError("운영 환경에서는 APP_ENCRYPTION_KEY를 반드시 설정해야 합니다.")
        if self.admin_api_key == DEFAULT_ADMIN_API_KEY:
            raise RuntimeError("운영 환경에서는 APP_ADMIN_API_KEY를 반드시 설정해야 합니다.")


@lru_cache
def get_settings() -> Settings:
    return Settings()
