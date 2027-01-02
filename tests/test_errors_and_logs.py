import json
import logging
import sys

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.logs import JsonFormatter
from app.main import create_app


def client() -> TestClient:
    return TestClient(create_app(Settings(env="test")))


def test_request_id_is_kept_when_valid() -> None:
    response = client().get("/health", headers={"X-Request-ID": "abc-123"})

    assert response.headers["X-Request-ID"] == "abc-123"


@pytest.mark.parametrize("given", ["", "a" * 65, "has space", "sk_0123456789ab_secret"])
def test_bad_request_id_is_replaced(given: str) -> None:
    returned = client().get("/health", headers={"X-Request-ID": given}).headers["X-Request-ID"]

    assert returned != given and len(returned) == 32


@pytest.mark.parametrize(
    ("method", "path", "status", "code"),
    [("GET", "/nope", 404, "not_found"), ("POST", "/health", 405, "method_not_allowed")],
)
def test_framework_errors_use_the_same_shape(
    method: str, path: str, status: int, code: str
) -> None:
    response = client().request(method, path)

    assert response.status_code == status
    assert response.json()["error"]["code"] == code
    assert set(response.json()["error"]) == {"code", "message", "retry_after"}
    assert "X-Request-ID" in response.headers


def test_no_database_is_503() -> None:
    response = client().get("/v1/config")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "unavailable"


def test_exception_text_is_never_formatted() -> None:
    try:
        raise RuntimeError("password=hunter2")
    except RuntimeError:
        record = logging.LogRecord("x", logging.ERROR, __file__, 1, "failed", None, sys.exc_info())

    line = JsonFormatter().format(record)

    assert "hunter2" not in line
    assert json.loads(line)["error_type"] == "RuntimeError"
