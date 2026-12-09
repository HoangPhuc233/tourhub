from functools import lru_cache
from typing import Literal

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_JWT_SECRET = "dev-only-change-me-0123456789abcdef"
DEV_INTERNAL_KEY = "dev-internal-key"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: Literal["development", "production"] = "development"
    database_url: str = "postgresql+psycopg://tourhub:tourhub@localhost:5432/tourhub"
    promo_mode: Literal["noop", "http"] = "noop"
    promo_base_url: str = "http://localhost:8100"
    promo_timeout_seconds: float = 2.0
    promo_internal_key: str = DEV_INTERNAL_KEY
    # Chỉ dùng khi phát triển. Môi trường thật phải đặt JWT_SECRET riêng.
    jwt_secret: str = DEV_JWT_SECRET
    jwt_expire_minutes: int = 60
    # Bật báo lỗi qua Sentry khi có DSN (để trống thì tắt).
    sentry_dsn: str | None = None
    # Production chỉ tạo tài khoản admin mẫu khi đặt mật khẩu này.
    seed_admin_password: str | None = None

    @field_validator("database_url")
    @classmethod
    def use_psycopg_driver(cls, url: str) -> str:
        # Railway/Render cho URL dạng postgres:// hoặc postgresql://; SQLAlchemy cần chỉ rõ driver.
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url[len(prefix) :]
        return url

    @model_validator(mode="after")
    def no_dev_secrets_in_production(self) -> "Settings":
        if self.environment == "production":
            if self.jwt_secret == DEV_JWT_SECRET or len(self.jwt_secret) < 32:
                raise ValueError("Production cần JWT_SECRET riêng, dài ít nhất 32 ký tự")
            if self.promo_mode == "http" and self.promo_internal_key == DEV_INTERNAL_KEY:
                raise ValueError("Production cần PROMO_INTERNAL_KEY riêng")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
