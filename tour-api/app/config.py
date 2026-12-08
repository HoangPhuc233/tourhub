from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://tourhub:tourhub@localhost:5432/tourhub"
    promo_mode: Literal["noop", "http"] = "noop"
    promo_base_url: str = "http://localhost:8100"
    promo_timeout_seconds: float = 2.0


@lru_cache
def get_settings() -> Settings:
    return Settings()
