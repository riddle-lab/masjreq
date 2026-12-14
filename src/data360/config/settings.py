"""Central application settings for Data360."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration. Domain code reads settings, not os.environ."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "local"
    log_level: str = "INFO"
    app_host: str = "127.0.0.1"
    app_port: int = 8000

    postgres_host: str = "127.0.0.1"
    postgres_port: int = 5432
    postgres_db: str = "data360"
    postgres_user: str = "data360_app"
    postgres_password: str = "data360_app_dev"

    data_root: Path = Field(default=Path("./data"), validation_alias="DATA360_DATA_ROOT")
    storage_backend: str = Field(default="local", validation_alias="DATA360_STORAGE_BACKEND")
    cors_origins: str = Field(
        default="http://localhost:3000,http://127.0.0.1:3000",
        validation_alias="DATA360_CORS_ORIGINS",
    )

    auth_secret: str = Field(default="data360-dev-secret-change-me", validation_alias="AUTH_SECRET")
    auth_enforce: bool = Field(default=False, validation_alias="AUTH_ENFORCE")
    demo_user_password: str = Field(default="data360", validation_alias="DEMO_USER_PASSWORD")

    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5:1.5b"
    assistant_provider: str = Field(default="deterministic", validation_alias="ASSISTANT_PROVIDER")
    assistant_require_cloud: bool = Field(default=False, validation_alias="ASSISTANT_REQUIRE_CLOUD")

    demo_as_of: str = "2026-12-14T00:00:00Z"
    demo_seed: int = 42

    @property
    def database_dsn(self) -> str:
        return (
            f"host={self.postgres_host} port={self.postgres_port} dbname={self.postgres_db} "
            f"user={self.postgres_user} password={self.postgres_password}"
        )

    def cors_origin_list(self) -> list[str]:
        return [p.strip() for p in self.cors_origins.split(",") if p.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
