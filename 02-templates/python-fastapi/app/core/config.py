"""
Application configuration.

Locally: loads .env, then .env.<APP_ENV> on top. Set APP_ENV=local (default).
On AWS (06-platform): variables come from the ECS task definition:
APP_ENV=dev|staging|prod, LOG_FORMAT=json, DB_HOST, DB_PORT, DB_NAME, and
DB_USER / DB_PASSWORD from Secrets Manager. No .env file is used there.

Database: set DATABASE_URL, or the DB_* parts and the URL is built from them
(with the password escaped; RDS-generated passwords contain special characters).
"""

import os
from typing import Literal

from pydantic import AliasChoices, Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL, make_url

_env = os.environ.get("APP_ENV") or os.environ.get("ENVIRONMENT") or "local"

PRODUCTION_ENVS = frozenset({"prod", "production"})
DEPLOYED_ENVS = PRODUCTION_ENVS | {"dev", "staging"}
# Placeholder values from the .env examples; never valid in production.
PLACEHOLDER_SECRETS = frozenset(
    {
        "change-me-in-production",
        "your-secret-key-here",
        "your-32-char-random-secret-key-here",
        "local-dev-secret-not-for-prod",
    }
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", f".env.{_env}"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    APP_NAME: str = "exotica-api"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False
    ENVIRONMENT: str = Field(default=_env, validation_alias=AliasChoices("APP_ENV", "ENVIRONMENT"))
    LOG_FORMAT: Literal["json", "text"] | None = None

    # Database: either a full URL, or its parts.
    DATABASE_URL: SecretStr | None = None
    DB_HOST: str = "db"
    DB_PORT: int = 5432
    DB_NAME: str = "app"
    DB_USER: str = "postgres"
    DB_PASSWORD: SecretStr = SecretStr("postgres")

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]

    # Security. Optional until the app signs something (sessions, tokens);
    # then pass it from Secrets Manager like DB_PASSWORD.
    SECRET_KEY: SecretStr | None = None

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT in PRODUCTION_ENVS

    @property
    def use_json_logs(self) -> bool:
        if self.LOG_FORMAT:
            return self.LOG_FORMAT == "json"
        return self.ENVIRONMENT in DEPLOYED_ENVS

    @property
    def database_url(self) -> URL:
        """SQLAlchemy URL. Pass it as an object; str() hides the password."""
        if self.DATABASE_URL:
            return make_url(self.DATABASE_URL.get_secret_value())
        return URL.create(
            "postgresql+asyncpg",
            username=self.DB_USER,
            password=self.DB_PASSWORD.get_secret_value(),
            host=self.DB_HOST,
            port=self.DB_PORT,
            database=self.DB_NAME,
        )

    @model_validator(mode="after")
    def _refuse_unsafe_production(self) -> "Settings":
        if not self.is_production:
            return self
        problems = []
        if self.DEBUG:
            problems.append("DEBUG must be false")
        if self.SECRET_KEY and self.SECRET_KEY.get_secret_value() in PLACEHOLDER_SECRETS:
            problems.append("SECRET_KEY is a placeholder value")
        if "*" in self.CORS_ORIGINS:
            problems.append("CORS_ORIGINS must list origins, not '*'")
        if problems:
            raise ValueError(f"unsafe settings for {self.ENVIRONMENT}: " + "; ".join(problems))
        return self


settings = Settings()
