"""Tenant context through a real pool, logged in as `app` (server must allow it)."""

from collections.abc import Generator
from contextlib import suppress
from uuid import UUID

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg.conninfo import make_conninfo

from app.config import Settings
from app.db import Database, DatabaseError, TenantConnection
from app.main import create_app

from .conftest import Seed


@pytest.fixture
def app_url(empty_db: str, seed: Seed) -> str:
    return make_conninfo(empty_db, user="app")


@pytest.fixture
def database(app_url: str) -> Generator[Database]:
    # One connection, so every transaction below reuses it.
    db = Database(app_url, max_size=1, timeout=2)
    db.open()
    yield db
    db.close()


def visible(conn: TenantConnection) -> tuple[list[UUID], list[UUID]]:
    tenants = conn.execute("SELECT id FROM tenants").fetchall()
    bots = conn.execute("SELECT id FROM bots").fetchall()
    return [row[0] for row in tenants], [row[0] for row in bots]


def state(conn: TenantConnection) -> tuple[int, str | None]:
    row = conn.execute("SELECT pg_backend_pid(), current_setting('app.tenant', true)").fetchone()
    assert row
    return row[0], row[1]


def raw_state(db: Database) -> tuple[int, str | None, list[UUID]]:
    """Reach into the private pool to see what a query without context would get."""
    pool = db._Database__pool  # type: ignore[attr-defined]
    with pool.connection() as conn:  # pyright: ignore
        pid, tenant = state(conn)  # pyright: ignore
        return pid, tenant, visible(conn)[1]  # pyright: ignore


def test_one_reused_connection_never_crosses_tenants(database: Database, seed: Seed) -> None:
    pids: set[int] = set()
    for tenant, bot in [(seed.tenant_a, seed.bot_a), (seed.tenant_b, seed.bot_b)] * 2:
        with database.tenant(tenant) as conn:
            assert visible(conn) == ([tenant], [bot])
            pids.add(state(conn)[0])
        pid, setting, bots = raw_state(database)
        pids.add(pid)
        assert (setting, bots) == ("", [])
    assert len(pids) == 1


def test_cannot_read_or_change_another_tenant(database: Database, seed: Seed) -> None:
    with database.tenant(seed.tenant_a) as conn:
        assert conn.execute("SELECT 1 FROM bots WHERE id = %s", [seed.bot_b]).fetchone() is None
        update = conn.execute("UPDATE bots SET mode = 'hybrid' WHERE id = %s", [seed.bot_b])
        assert update.rowcount == 0
    with database.tenant(seed.tenant_b) as conn:
        assert conn.execute("SELECT mode FROM bots").fetchone() == ("strict",)


def test_unknown_tenant_sees_nothing(database: Database) -> None:
    with database.tenant(UUID(int=0)) as conn:
        assert visible(conn) == ([], [])


@pytest.mark.parametrize("bad", [None, "", "not-a-uuid"])
def test_missing_or_bad_tenant_is_rejected(database: Database, bad: object) -> None:
    with pytest.raises(ValueError), database.tenant(bad):  # type: ignore[arg-type]
        pytest.fail("no connection may be handed out")


def test_success_commits(database: Database, seed: Seed) -> None:
    with database.tenant(seed.tenant_a) as conn:
        conn.execute("UPDATE bots SET mode = 'hybrid'")
    with database.tenant(seed.tenant_a) as conn:
        assert conn.execute("SELECT mode FROM bots").fetchone() == ("hybrid",)


@pytest.mark.parametrize("failure", ["python", "sql"])
def test_failure_rolls_back_and_releases(database: Database, seed: Seed, failure: str) -> None:
    expected = RuntimeError if failure == "python" else psycopg.errors.DivisionByZero
    with pytest.raises(expected), database.tenant(seed.tenant_a) as conn:
        conn.execute("UPDATE bots SET mode = 'hybrid'")
        if failure == "sql":
            conn.execute("SELECT 1 / 0")
        raise RuntimeError("boom")

    assert raw_state(database)[1:] == ("", [])
    with database.tenant(seed.tenant_b) as conn:  # the only connection was returned
        assert visible(conn) == ([seed.tenant_b], [seed.bot_b])
    with database.tenant(seed.tenant_a) as conn:
        assert conn.execute("SELECT mode FROM bots").fetchone() == ("strict",)


@pytest.mark.parametrize("statement", [b"SELECT 1 / 0", b"COMMIT", b"ROLLBACK"])
def test_broken_transaction_is_not_reported_as_success(
    database: Database, seed: Seed, statement: bytes
) -> None:
    with (
        pytest.raises(DatabaseError),
        database.tenant(seed.tenant_a) as conn,
        suppress(psycopg.errors.DivisionByZero),  # swallowed by careless code
    ):
        conn.execute(statement)


def test_setting_ends_with_its_transaction(database: Database, seed: Seed) -> None:
    with pytest.raises(DatabaseError), database.tenant(seed.tenant_a) as conn:
        conn.execute("COMMIT")
        assert state(conn)[1] == ""
        assert visible(conn) == ([], [])


def test_manual_commit_inside_the_block_is_refused(database: Database, seed: Seed) -> None:
    with pytest.raises(psycopg.ProgrammingError), database.tenant(seed.tenant_a) as conn:
        conn.commit()


def test_session_level_setting_is_wiped_on_return(database: Database, seed: Seed) -> None:
    with database.tenant(seed.tenant_a) as conn:
        conn.execute("SELECT set_config('app.tenant', %s, false)", [str(seed.tenant_b)])
    assert raw_state(database)[1:] == ("", [])


def test_lost_connection_is_replaced(database: Database, empty_db: str, seed: Seed) -> None:
    with (
        pytest.raises(psycopg.OperationalError),
        database.tenant(seed.tenant_a) as conn,
        psycopg.connect(empty_db, autocommit=True) as admin,
    ):
        admin.execute("SELECT pg_terminate_backend(%s, 2000)", [state(conn)[0]])
        conn.execute("SELECT 1")

    with database.tenant(seed.tenant_b) as conn:
        assert visible(conn) == ([seed.tenant_b], [seed.bot_b])


def test_exhausted_pool_fails_cleanly(database: Database, seed: Seed) -> None:
    with (
        database.tenant(seed.tenant_a),
        pytest.raises(DatabaseError),
        database.tenant(seed.tenant_b),
    ):
        pytest.fail("the pool holds one connection")


@pytest.mark.parametrize("user", ["postgres", "operator", "migrator"])
def test_refuses_any_role_but_app(empty_db: str, seed: Seed, user: str) -> None:
    with pytest.raises(DatabaseError, match="unprivileged 'app'"):
        Database(make_conninfo(empty_db, user=user)).open()


def test_bad_connection_string_is_not_echoed() -> None:
    with pytest.raises(DatabaseError) as caught:
        Database("s3cret-password")
    assert "s3cret" not in str(caught.value)


def test_application_opens_and_closes_the_pool(app_url: str, seed: Seed) -> None:
    app = create_app(Settings.model_validate({"env": "test", "database_url": app_url}))

    with TestClient(app):
        database: Database = app.state.database
        with database.tenant(seed.tenant_a) as conn:
            assert visible(conn) == ([seed.tenant_a], [seed.bot_a])

    with pytest.raises(Exception, match="closed"), database.tenant(seed.tenant_a):
        pytest.fail("pool should be closed")
