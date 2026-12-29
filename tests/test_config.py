import pytest

from app.config import ConfigError, load_settings
from app.main import create_app


def test_defaults() -> None:
    settings = load_settings()

    assert settings.env == "development"
    assert settings.log_level == "INFO"


def test_reads_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("APP_LOG_LEVEL", "WARNING")

    settings = load_settings()

    assert settings.env == "production"
    assert settings.log_level == "WARNING"


@pytest.mark.parametrize("name", ["APP_ENV", "APP_LOG_LEVEL"])
def test_invalid_value_names_variable_but_hides_value(
    monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    monkeypatch.setenv(name, "s3cret-value")

    with pytest.raises(ConfigError) as caught:
        load_settings()

    assert name in str(caught.value)
    assert "s3cret-value" not in str(caught.value)


def test_app_refuses_to_start_with_invalid_config(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "staging")

    with pytest.raises(ConfigError):
        create_app()
