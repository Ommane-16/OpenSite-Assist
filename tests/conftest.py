import os

import pytest


@pytest.fixture(autouse=True)
def clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep the developer's own APP_ variables out of the tests."""
    for name in list(os.environ):
docker        if name.upper().startswith("APP_"):
            monkeypatch.delenv(name)
