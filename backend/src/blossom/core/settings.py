from functools import lru_cache

from pydantic import PostgresDsn, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_CONFIG = SettingsConfigDict(env_file=".env", extra="ignore", frozen=True)


class Settings(BaseSettings):
    model_config = ENV_CONFIG

    core_database_url: PostgresDsn
    ops_database_url: PostgresDsn
    agents_database_url: PostgresDsn
    cors_origins: list[str] = ["http://localhost:5173"]


class MigrationSettings(BaseSettings):
    model_config = ENV_CONFIG

    admin_database_url: PostgresDsn
    app_db_password: SecretStr
    agent_ro_db_password: SecretStr
    agent_writer_db_password: SecretStr
    core_mock_db_password: SecretStr


@lru_cache
def get_settings() -> Settings:
    return Settings()
