"""Application settings, read from environment variables."""

from typing import Literal

from pydantic import Field, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


class ConfigError(RuntimeError):
    """Raised when the environment holds an invalid setting."""


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="APP_", frozen=True)

    env: Literal["development", "test", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    # Connection for the `app` role. No database pool is opened without it.
    database_url: SecretStr | None = None
    database_pool_max_size: int = Field(default=10, ge=1, le=100)


def load_settings() -> Settings:
    """Load settings, naming bad variables without echoing their values."""
    try:
        return Settings()
    except ValidationError as exc:
        problems = "; ".join(
            f"APP_{str(error['loc'][0]).upper()}: {error['msg']}" for error in exc.errors()
        )
        raise ConfigError(f"Invalid configuration: {problems}") from None
