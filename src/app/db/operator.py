"""Operator database access (ADR-015). Used by the CLI only, never by the web app."""

from collections.abc import Generator
from contextlib import contextmanager
from typing import Any, LiteralString
from uuid import UUID

import psycopg
from psycopg.conninfo import conninfo_to_dict

from app.db.database import DatabaseError

Row = tuple[Any, ...]


class Operator:
    def __init__(self, conn: psycopg.Connection) -> None:
        self._conn = conn

    def _one(self, query: LiteralString, params: list[object]) -> Row:
        row = self._conn.execute(query, params).fetchone()
        if row is None:
            raise DatabaseError("Nothing was returned")
        return row

    def create_tenant(self, name: str) -> UUID:
        return self._one("INSERT INTO tenants (name) VALUES (%s) RETURNING id", [name])[0]

    def list_tenants(self) -> list[Row]:
        return self._conn.execute(
            "SELECT id, name, status, daily_spend_cap FROM tenants ORDER BY created_at, id"
        ).fetchall()

    def pause_tenant(self, tenant_id: UUID) -> None:
        cursor = self._conn.execute(
            "UPDATE tenants SET status = 'paused' WHERE id = %s AND status <> 'deleting'",
            [tenant_id],
        )
        if cursor.rowcount != 1:
            raise DatabaseError("No such tenant")

    def create_bot(self, tenant_id: UUID, mode: str) -> UUID:
        return self._one(
            "INSERT INTO bots (tenant_id, mode) VALUES (%s, %s) RETURNING id", [tenant_id, mode]
        )[0]

    def list_bots(self, tenant_id: UUID) -> list[Row]:
        return self._conn.execute(
            "SELECT id, mode FROM bots WHERE tenant_id = %s ORDER BY created_at, id", [tenant_id]
        ).fetchall()

    def add_secret_key(
        self, tenant_id: UUID, bot_id: UUID | None, scope: str, prefix: str, digest: bytes
    ) -> UUID:
        return self._one(
            "INSERT INTO api_keys (tenant_id, bot_id, type, scope, prefix, hash) "
            "VALUES (%s, %s, 'secret', %s, %s, %s) RETURNING id",
            [tenant_id, bot_id, scope, prefix, digest],
        )[0]

    def list_keys(self, tenant_id: UUID) -> list[Row]:
        return self._conn.execute(
            "SELECT id, prefix, scope, bot_id, created_at, revoked_at FROM api_keys "
            "WHERE tenant_id = %s ORDER BY created_at, id",
            [tenant_id],
        ).fetchall()

    def revoke_key(self, key_id: UUID) -> None:
        cursor = self._conn.execute(
            "UPDATE api_keys SET revoked_at = now() WHERE id = %s AND revoked_at IS NULL", [key_id]
        )
        if cursor.rowcount != 1:
            raise DatabaseError("No such active key")


@contextmanager
def operator_session(conninfo: str) -> Generator[Operator]:
    """One transaction logged in as `operator`. Errors never quote values."""
    try:
        conninfo_to_dict(conninfo)
        with psycopg.connect(conninfo, connect_timeout=5) as conn:
            row = conn.execute("SELECT session_user = 'operator'").fetchone()
            if row != (True,):
                raise DatabaseError("The CLI must log in as the 'operator' role")
            yield Operator(conn)
    except psycopg.errors.ForeignKeyViolation:
        raise DatabaseError("Unknown tenant, or the bot belongs to another tenant") from None
    except psycopg.errors.CheckViolation:
        raise DatabaseError("A value is not allowed") from None
    except psycopg.Error as exc:
        raise DatabaseError(f"Database operation failed ({type(exc).__name__})") from None
