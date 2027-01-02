"""The config endpoint against real Postgres, logged in as `app`."""

import json
from collections.abc import Generator
from dataclasses import dataclass
from typing import Any
from uuid import UUID, uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg.conninfo import make_conninfo

from app.auth.keys import generate_key
from app.config import Settings
from app.db.operator import operator_session
from app.main import create_app
from app.tenants import config

from .conftest import Seed


@dataclass
class Api:
    client: TestClient
    operator_url: str
    admin_url: str
    seed: Seed

    def key(self, tenant: UUID, scope: str = "admin", bot: UUID | None = None) -> str:
        new = generate_key()
        with operator_session(self.operator_url) as operator:
            operator.add_secret_key(tenant, bot, scope, new.prefix, new.digest)
        return new.key

    def call(
        self, method: str, key: str | None, body: object = None, **params: object
    ) -> tuple[int, Any]:
        headers = {"Authorization": f"Bearer {key}"} if key else {}
        response = self.client.request(
            method,
            "/v1/config",
            headers=headers,
            json=body,
            params={k: str(v) for k, v in params.items()},
        )
        return response.status_code, response.json()


@pytest.fixture
def api(empty_db: str, seed: Seed) -> Generator[Api]:
    url = make_conninfo(empty_db, user="app")
    app = create_app(Settings.model_validate({"env": "test", "database_url": url}))
    with TestClient(app) as client:
        yield Api(client, make_conninfo(empty_db, user="operator"), empty_db, seed)


def test_each_tenant_reads_only_its_own_config(api: Api, seed: Seed) -> None:
    for tenant, bot in ((seed.tenant_a, seed.bot_a), (seed.tenant_b, seed.bot_b)):
        status, body = api.call("GET", api.key(tenant))
        assert status == 200
        assert (body["bot_id"], body["general_knowledge"]) == (str(bot), False)
        assert set(body) == set(config.BotConfig.model_fields)


@pytest.mark.parametrize("method", ["GET", "PATCH"])
def test_other_and_missing_bots_look_the_same(api: Api, seed: Seed, method: str) -> None:
    key = api.key(seed.tenant_a)
    other = api.call(method, key, {"mode": "hybrid"}, bot_id=seed.bot_b)
    missing = api.call(method, key, {"mode": "hybrid"}, bot_id=uuid4())

    assert other == missing
    assert other[0] == 403 and other[1]["error"]["code"] == "bot_not_allowed"
    assert api.call("GET", api.key(seed.tenant_b))[1]["mode"] == "strict"


def test_bot_choice(api: Api, seed: Seed) -> None:
    with operator_session(api.operator_url) as operator:
        second = operator.create_bot(seed.tenant_a, "hybrid")
    wide, bound = api.key(seed.tenant_a), api.key(seed.tenant_a, bot=second)

    assert api.call("GET", wide)[0] == 400
    assert api.call("GET", wide, bot_id=seed.bot_a)[1]["mode"] == "strict"
    assert api.call("GET", bound)[1]["bot_id"] == str(second)
    assert api.call("GET", bound, bot_id=seed.bot_a)[0] == 403
    assert api.call("PATCH", bound, {"mode": "strict"}, bot_id=seed.bot_a)[0] == 403


def test_version_rises_only_on_real_change(api: Api, seed: Seed) -> None:
    key = api.key(seed.tenant_a)
    patch = {"mode": "hybrid", "contact_text": "Mail us"}

    assert api.call("PATCH", key, patch)[1]["config_version"] == 2
    assert api.call("PATCH", key, patch)[1]["config_version"] == 2
    assert api.call("PATCH", key, {})[1]["config_version"] == 2
    status, body = api.call("PATCH", key, {"contact_text": None})
    assert (status, body["contact_text"], body["config_version"]) == (200, None, 3)
    assert api.call("GET", key)[1] == body


@pytest.mark.parametrize(
    "body",
    [
        {"mode": "loose"},
        {"mode": None},
        {"partial_behaviour": "ignore"},
        {"fallback_text": ""},
        {"fallback_text": "x" * 1001},
        {"fallback_text": None},
        {"fallback_text": "a\x00b"},
        {"contact_text": "x" * 501},
        {"contact_text": 5},
        {"general_knowledge": True},
        {"theme": None},
        {"theme": []},
        {"theme": "dark"},
        *[
            {"theme": theme}
            for theme in (
                {"primary_color": "red"},
                {"primary_color": "#fff"},
                {"primary_color": "#12345g"},
                {"primary_color": "#123456;}body{display:none"},
                {"primary_color": "#123456\n"},
                {"primary_color": "url(https://evil.example)"},
                {"primary_color": None},
                {"position": "top-left"},
                {"position": "bottom-left; color:red"},
                {"title": ""},
                {"title": "   "},
                {"title": "x" * 61},
                {"title": "two\nlines"},
                {"title": "a\x00b"},
                {"title": 5},
                {"greeting": "x" * 301},
                {"greeting": "a\x1bb"},
                {"css": "body{}"},
                {"title": "ok", "tenant_id": str(uuid4())},
            )
        ],
        {"thresholds": {}},
        {"config_version": 99},
        {"tenant_id": str(uuid4())},
        {"bot_id": str(uuid4())},
        {"mode": "hybrid", "extra": 1},
        [],
        None,
    ],
)
def test_invalid_patch_changes_nothing(api: Api, seed: Seed, body: object) -> None:
    key = api.key(seed.tenant_a)
    before = api.call("GET", key)[1]

    status, response = api.call("PATCH", key, body)

    assert (status, response["error"]["code"]) == (400, "invalid_request")
    assert api.call("GET", key)[1] == before


def test_theme_is_normalised_replaced_and_reset(api: Api, seed: Seed) -> None:
    key = api.key(seed.tenant_a)
    full = {
        "primary_color": "#A1B2C3",
        "position": "bottom-left",
        "title": "  Help  ",
        "greeting": "Hi\r\nthere",
    }
    stored = full | {"primary_color": "#a1b2c3", "title": "Help", "greeting": "Hi\nthere"}

    status, body = api.call("PATCH", key, {"theme": full})
    assert (status, body["theme"], body["config_version"]) == (200, stored, 2)
    # The same effective theme, differently written, is not a change.
    assert api.call("PATCH", key, {"theme": full})[1]["config_version"] == 2
    assert api.call("PATCH", key, {"mode": "strict"})[1]["theme"] == stored

    body = api.call("PATCH", key, {"theme": {"title": "x" * 60}})[1]
    assert (body["theme"], body["config_version"]) == ({"title": "x" * 60}, 3)
    for _ in range(2):  # reset, then reset again
        body = api.call("PATCH", key, {"theme": {}})[1]
        assert (body["theme"], body["config_version"]) == ({}, 4)
    assert api.call("GET", key)[1] == body


def test_theme_text_stays_literal_and_boundaries_are_accepted(api: Api, seed: Seed) -> None:
    theme = {"title": "<script>alert(1)</script>", "greeting": "<b>&amp;</b>".ljust(300, "!")}
    key = api.key(seed.tenant_a)

    assert api.call("PATCH", key, {"theme": theme})[1]["theme"] == theme
    assert api.call("PATCH", key, {"theme": {"greeting": ""}})[1]["theme"] == {"greeting": ""}


def test_unpaired_surrogate_is_rejected(api: Api, seed: Seed) -> None:
    response = api.client.patch(
        "/v1/config",
        content=rb'{"fallback_text": "\ud800"}',
        headers={
            "Authorization": f"Bearer {api.key(seed.tenant_a)}",
            "Content-Type": "application/json",
        },
    )

    assert response.status_code == 400


def test_tenant_id_in_query_or_header_is_ignored(api: Api, seed: Seed) -> None:
    response = api.client.get(
        f"/v1/config?tenant_id={seed.tenant_b}",
        headers={
            "Authorization": f"Bearer {api.key(seed.tenant_a)}",
            "X-Tenant-ID": str(seed.tenant_b),
        },
    )

    assert response.json()["bot_id"] == str(seed.bot_a)


def test_authentication_and_authorization_failures(api: Api, seed: Seed) -> None:
    admin, chat = api.key(seed.tenant_a), api.key(seed.tenant_a, "chat")
    revoked = api.key(seed.tenant_a)
    with operator_session(api.operator_url) as operator:
        operator.revoke_key(operator.list_keys(seed.tenant_a)[-1][0])

    for bad in (None, "nonsense", generate_key().key, revoked):
        status, body = api.call("GET", bad)
        assert (status, body["error"]["code"]) == (401, "unauthorized")
        assert api.call("PATCH", bad, {"mode": "hybrid"})[0] == 401
    for method in ("GET", "PATCH"):
        assert api.call(method, chat, {})[1]["error"]["code"] == "insufficient_scope"
    with operator_session(api.operator_url) as operator:
        operator.pause_tenant(seed.tenant_a)
    status, body = api.call("PATCH", admin, {"mode": "hybrid"})
    assert (status, body["error"]["code"]) == (403, "tenant_paused")


def test_database_outage_is_a_safe_503(api: Api, seed: Seed) -> None:
    key = api.key(seed.tenant_a)
    with psycopg.connect(api.admin_url, autocommit=True) as admin:
        admin.execute("REVOKE CONNECT ON DATABASE " + admin.info.dbname + " FROM app")  # type: ignore[arg-type]
        admin.execute(
            "SELECT pg_terminate_backend(pid, 2000) FROM pg_stat_activity WHERE usename = 'app' "
            "AND datname = current_database()"
        )

    status, body = api.call("GET", key)

    assert (status, body["error"]["code"]) == (503, "unavailable")
    assert "postgres" not in json.dumps(body).lower()


def test_internal_error_is_hidden_and_logs_hold_no_secrets(
    api: Api, seed: Seed, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    create_app(Settings(env="test"))  # rebind the log handler to the captured stream
    key = api.key(seed.tenant_a)
    api.call("PATCH", key, {"fallback_text": "private-tenant-text"})
    api.client.get(f"/v1/config?key={key}", headers={"Authorization": f"Bearer {key}"})

    def explode(*args: object, **kwargs: object) -> None:
        raise RuntimeError(f"SELECT secret FROM x; password=hunter2 {key}")  # noqa: S608

    monkeypatch.setattr(config, "load", explode)
    response = api.client.get(
        "/v1/config", headers={"Authorization": f"Bearer {key}", "X-Request-ID": "trace-me"}
    )

    assert response.status_code == 500
    assert response.headers["X-Request-ID"] == "trace-me"
    assert "hunter2" not in response.text and "SELECT" not in response.text

    text = capsys.readouterr().err
    lines = [json.loads(line) for line in text.splitlines() if line.startswith("{")]
    for secret in (key, key[16:], "hunter2", "private-tenant-text", "Bearer"):
        assert secret not in text
    failed = [line for line in lines if line.get("request_id") == "trace-me"]
    assert [line["event"] for line in failed] == ["request_failed", "request"]
    assert failed[0]["error_type"] == "RuntimeError" and failed[0]["stack"]
    assert failed[1]["status"] == 500 and failed[1]["route"] == "/v1/config"
    assert failed[1]["tenant_id"] == str(seed.tenant_a)
    assert any(line.get("changed") == ["fallback_text"] for line in lines)
