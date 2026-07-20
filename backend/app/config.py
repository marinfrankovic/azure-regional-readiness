from functools import lru_cache
from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=("../.env.local", ".env", ".env.local"), extra="ignore")

    app_name: str = "Azure Regional Readiness"
    app_username: str = "admin"
    app_password: str = ""
    database_url: str = "sqlite+aiosqlite:///./az_readiness_local.db"
    app_user_file: str = "../.local/app-user.json"
    app_session_secret: str = Field(default="local-development-only-change-me")
    cors_origins: str = "http://localhost:5173"
    report_container: str = "reports"
    azure_storage_connection_string: str | None = None
    frontend_dist: str = "../frontend/dist"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def user_file_path(self) -> Path:
        return Path(self.app_user_file).resolve()


@lru_cache
def get_settings() -> Settings:
    return Settings()
