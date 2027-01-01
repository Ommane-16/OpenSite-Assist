"""Lookup and CLI, each through its real database login."""

import logging
import re
from collections.abc import Generator
from uuid import UUID

import psycopg
import pytest
from psycopg.conninfo import make_conninfo

from app import cli
from app.auth.keys import KeyIdentity, authenticate, generate_key, hash_key
from app.db import Database

from .conftest import Connect, Seed

Run = pytest.CaptureFixture[str]


@pytest.fixture
def database(empty_db: str, seed: Seed) -> Generator[Database]:
    db = Database(make_conninfo(empty_db, user="app"), max_size=1, timeout=2)
    db.open()
    yield db
    db.close()


@pytest.fixture(autouse=True)
def operator_url(monkeypatch: pytest.MonkeyPatch, empty_db: str, seed: Seed) -> None:
    monkeypatch.setenv("APP_OPERATOR_DATABASE_URL", make_conninfo(empty_db, user="operator"))


def admin(capsys: Run, *argv: object) -> str:
    cli.main([str(a) for a in argv])
    return capsys.readouterr().out


def issue(capsys: Run, tenant: UUID, *extra: object, scope: str = "admin") -> tuple[UUID, str]:
    out = admin(capsys, "key", "create", "--tenant", tenant, "--scope", scope, *extra)
    found = re.search(r"id: (\S+)\nkey: (\S+)\n", out)
    assert found
    return UUID(found[1]), found[2]


def test_each_key_resolves_to_its_own_tenant(database: Database, seed: Seed, capsys: Run) -> None:
    _, key_a = issue(capsys, seed.tenant_a)
    _, key_b = issue(capsys, seed.tenant_b, "--bot", seed.bot_b, scope="chat")

    assert authenticate(database, key_a) == KeyIdentity(seed.tenant_a, None, "admin", "active")
    assert authenticate(database, key_b) == KeyIdentity(seed.tenant_b, seed.bot_b, "chat", "active")


def test_wrong_secret_or_swapped_prefix_is_rejected(
    database: Database, seed: Seed, capsys: Run
) -> None:
    _, key_a = issue(capsys, seed.tenant_a)
    _, key_b = issue(capsys, seed.tenant_b)

    assert authenticate(database, generate_key().key) is None
    assert authenticate(database, key_a[:16] + key_b[16:]) is None
    assert authenticate(database, key_a[:-43] + "A" * 43) is None


@pytest.mark.parametrize(
    "bad",
    ["", "sk_", "pk_0123456789ab_" + "a" * 43, "sk_0123456789ab_short", "x" * 10_000,
     "sk_0123456789ab_" + "a" * 43 + "\n", "sk_0123456789ab_' OR 1=1 --"],
)  # fmt: skip
def test_malformed_keys_are_rejected(database: Database, bad: str) -> None:
    assert authenticate(database, bad) is None


def test_revocation_is_immediate_and_permanent(
    database: Database, seed: Seed, capsys: Run, empty_db: str, connect: Connect
) -> None:
    key_id, key = issue(capsys, seed.tenant_a)
    _, other = issue(capsys, seed.tenant_a)

    assert admin(capsys, "key", "revoke", key_id) == "revoked\n"
    assert authenticate(database, key) is None
    assert authenticate(database, other) is not None
    with pytest.raises(SystemExit, match="No such active key"):
        admin(capsys, "key", "revoke", key_id)
    for statement in (
        b"UPDATE api_keys SET revoked_at = NULL WHERE id = %s",
        b"UPDATE api_keys SET revoked_at = now() + interval '1 day' WHERE id = %s",
    ):
        with pytest.raises(psycopg.errors.CheckViolation):
            connect("operator").execute(statement, [key_id])


def test_paused_is_reported_and_deleting_is_rejected(
    database: Database, seed: Seed, capsys: Run, empty_db: str
) -> None:
    _, key = issue(capsys, seed.tenant_a)

    admin(capsys, "tenant", "pause", seed.tenant_a)
    identity = authenticate(database, key)
    assert identity and identity.tenant_status == "paused"

    with psycopg.connect(empty_db) as superuser:
        superuser.execute("UPDATE tenants SET status = 'deleting'")
    assert authenticate(database, key) is None


def test_only_the_hash_is_stored_and_secrets_stay_out_of_output(
    database: Database,
    seed: Seed,
    capsys: Run,
    caplog: pytest.LogCaptureFixture,
    empty_db: str,
) -> None:
    caplog.set_level(logging.DEBUG)
    out = admin(capsys, "key", "create", "--tenant", seed.tenant_a, "--scope", "admin")
    found = re.search(r"key: (\S+)", out)
    assert found
    key = found[1]
    assert out.count(key) == 1

    with psycopg.connect(empty_db) as superuser:
        row = superuser.execute(
            "SELECT hash, row_to_json(api_keys)::text FROM api_keys WHERE prefix = %s", [key[:15]]
        ).fetchone()
    assert row and row[0] == hash_key(key)
    assert key not in row[1] and key[16:] not in row[1]

    listing = admin(capsys, "key", "list", "--tenant", seed.tenant_a)
    authenticate(database, key)
    assert key[16:] not in listing and hash_key(key).hex() not in listing
    assert key[16:] not in caplog.text


@pytest.mark.parametrize(
    "argv",
    [["key", "revoke", "SECRET"], ["key", "create", "--tenant", "SECRET", "--scope", "admin"],
     ["key", "create", "--scope", "SECRET"], ["tenant", "list", "SECRET"], ["SECRET"]],
)  # fmt: skip
def test_bad_arguments_are_not_echoed(argv: list[str], capsys: Run) -> None:
    with pytest.raises(SystemExit) as exit_info:
        cli.main(argv)

    captured = capsys.readouterr()
    assert exit_info.value.code == 2
    assert "SECRET" not in captured.out + captured.err


def test_cli_manages_tenants_and_bots(capsys: Run) -> None:
    tenant = admin(capsys, "tenant", "create", "Acme").strip()
    bot = admin(capsys, "bot", "create", "--tenant", tenant, "--mode", "hybrid").strip()

    assert f"{tenant}\tAcme\tactive" in admin(capsys, "tenant", "list")
    assert f"{bot}\thybrid" in admin(capsys, "bot", "list", "--tenant", tenant)


def test_key_cannot_be_issued_for_another_tenants_bot(seed: Seed, capsys: Run) -> None:
    with pytest.raises(SystemExit, match="another tenant"):
        issue(capsys, seed.tenant_a, "--bot", seed.bot_b)

    assert "key:" not in capsys.readouterr().out


@pytest.mark.parametrize("user", ["app", "migrator", "postgres"])
def test_cli_refuses_other_logins(
    monkeypatch: pytest.MonkeyPatch, empty_db: str, user: str, capsys: Run
) -> None:
    monkeypatch.setenv("APP_OPERATOR_DATABASE_URL", make_conninfo(empty_db, user=user))

    with pytest.raises(SystemExit, match="must log in as the 'operator'"):
        admin(capsys, "tenant", "list")


def test_connection_errors_hide_the_password(monkeypatch: pytest.MonkeyPatch, capsys: Run) -> None:
    monkeypatch.setenv("APP_OPERATOR_DATABASE_URL", "s3cret-password")

    with pytest.raises(SystemExit) as exit_info:
        admin(capsys, "tenant", "list")

    assert "s3cret" not in str(exit_info.value)


def test_lookup_function_is_locked_down(connect: Connect) -> None:
    row = (
        connect("app")
        .execute(
            "SELECT pg_get_userbyid(proowner), prosecdef, proconfig, "
            "has_function_privilege('app', oid, 'EXECUTE'), "
            "has_function_privilege('operator', oid, 'EXECUTE'), "
            "has_schema_privilege('key_lookup', 'public', 'CREATE') "
            "FROM pg_proc WHERE proname = 'lookup_api_key'"
        )
        .fetchone()
    )

    assert row == ("key_lookup", True, ["search_path=pg_catalog, pg_temp"], True, False, False)
