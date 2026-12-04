"""Settings: database URL building, platform variable names, production checks."""

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def make(**values) -> Settings:
    # _env_file=None: ignore any local .env file so tests see only these values.
    return Settings(_env_file=None, **values)


def test_builds_url_from_parts_and_escapes_password():
    settings = make(
        DB_HOST="db.example.internal",
        DB_PORT=5433,
        DB_NAME="orders",
        DB_USER="app",
        DB_PASSWORD="p@ss:w/rd%#?",
    )
    url = settings.database_url
    assert url.drivername == "postgresql+asyncpg"
    assert (url.host, url.port, url.database, url.username) == (
        "db.example.internal",
        5433,
        "orders",
        "app",
    )
    assert url.password == "p@ss:w/rd%#?"


def test_url_string_hides_password():
    settings = make(DB_PASSWORD="s3cret-value")
    assert "s3cret-value" not in str(settings.database_url)
    assert "s3cret-value" not in repr(settings)


def test_database_url_overrides_parts():
    settings = make(DATABASE_URL="sqlite+aiosqlite:///:memory:", DB_HOST="ignored")
    assert settings.database_url.drivername == "sqlite+aiosqlite"


def test_reads_platform_app_env_name(monkeypatch):
    monkeypatch.setenv("APP_ENV", "staging")
    assert make().ENVIRONMENT == "staging"


@pytest.mark.parametrize(
    ("environment", "log_format", "expected"),
    [
        ("local", None, False),
        ("dev", None, True),
        ("prod", None, True),
        ("prod", "text", False),
        ("local", "json", True),
    ],
)
def test_json_logs_when_deployed_or_requested(environment, log_format, expected):
    assert make(ENVIRONMENT=environment, LOG_FORMAT=log_format).use_json_logs is expected


@pytest.mark.parametrize(
    "unsafe",
    [
        {"DEBUG": True},
        {"SECRET_KEY": "your-secret-key-here"},
        {"CORS_ORIGINS": ["*"]},
    ],
)
def test_refuses_unsafe_production_settings(unsafe):
    with pytest.raises(ValidationError, match="unsafe settings for prod"):
        make(ENVIRONMENT="prod", **unsafe)


def test_same_settings_allowed_outside_production():
    settings = make(ENVIRONMENT="local", DEBUG=True, SECRET_KEY="your-secret-key-here")
    assert settings.DEBUG is True


def test_safe_production_settings_load():
    settings = make(ENVIRONMENT="prod", SECRET_KEY="a-real-random-value-from-secrets-manager")
    assert settings.is_production
