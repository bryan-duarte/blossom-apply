from functools import lru_cache

from pydantic import Field, PostgresDsn
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", frozen=True)

    core_mock_database_url: PostgresDsn
    failure_rate: float = Field(0.0, ge=0.0, le=1.0)


@lru_cache
def get_settings() -> Settings:
    return Settings()
