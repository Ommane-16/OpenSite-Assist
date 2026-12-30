"""A fresh database per test on a real, throwaway Postgres server.

TEST_DATABASE_URL must be a superuser connection. The bootstrap creates cluster-wide
roles, so never point it at a server that holds real data.
"""

import os
import uuid
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import make_conninfo

from app.db.migrate import migrate

ROOT = Path(__file__).parents[2]
MIGRATIONS = ROOT / "migrations"

Connect = Callable[[str], psycopg.Connection]


@pytest.fixture
def empty_db() -> Iterator[str]:
    """Superuser conninfo for a bootstrapped database with no migrations."""
    server = os.environ.get("TEST_DATABASE_URL")
    if not server:
        if os.environ.get("CI"):
            pytest.fail("TEST_DATABASE_URL must be set in CI")
        pytest.skip("TEST_DATABASE_URL is not set")
    name = f"test_{uuid.uuid4().hex}"
    with psycopg.connect(server, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        try:
            url = make_conninfo(server, dbname=name)
            with psycopg.connect(url, autocommit=True) as conn:
                conn.execute((ROOT / "setup" / "bootstrap.sql").read_bytes())
            yield url
        finally:
            admin.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(name)))


@pytest.fixture
def migrator_url(empty_db: str) -> str:
    return make_conninfo(empty_db, options="-c role=migrator")


@dataclass(frozen=True)
class Seed:
    tenant_a: uuid.UUID
    tenant_b: uuid.UUID
    bot_a: uuid.UUID
    bot_b: uuid.UUID


@pytest.fixture
def connect(empty_db: str, migrator_url: str) -> Iterator[Connect]:
    """Open an autocommit connection that has exactly the given role's rights."""
    migrate(migrator_url, MIGRATIONS)
    opened: list[psycopg.Connection] = []

    def open_as(role: str) -> psycopg.Connection:
        conn = psycopg.connect(empty_db, autocommit=True)
        opened.append(conn)
        conn.execute(sql.SQL("SET SESSION AUTHORIZATION {}").format(sql.Identifier(role)))
        return conn

    yield open_as
    for conn in opened:
        conn.close()


@pytest.fixture
def seed(connect: Connect) -> Seed:
    operator = connect("operator")
    ids = Seed(uuid.uuid4(), uuid.uuid4(), uuid.uuid4(), uuid.uuid4())
    for tenant, bot, label in ((ids.tenant_a, ids.bot_a, "a"), (ids.tenant_b, ids.bot_b, "b")):
        operator.execute("INSERT INTO tenants (id, name) VALUES (%s, %s)", [tenant, label])
        operator.execute("INSERT INTO bots (id, tenant_id) VALUES (%s, %s)", [bot, tenant])
        operator.execute(
            "INSERT INTO api_keys (tenant_id, type, scope, prefix, hash) "
            "VALUES (%s, 'secret', 'admin', %s, %s)",
            [tenant, label, b"not-a-real-hash"],
        )
    return ids
