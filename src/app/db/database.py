"""The only way application code reaches the database.

Every tenant query runs inside `Database.tenant()`: one transaction with `app.tenant`
set, which row-level security reads. The one exception is the API key lookup, which
happens before the tenant is known. The pool itself is private on purpose.
"""

from collections.abc import Generator
from contextlib import contextmanager
from uuid import UUID

import psycopg
from psycopg.conninfo import conninfo_to_dict
from psycopg.pq import TransactionStatus
from psycopg_pool import ConnectionPool, PoolTimeout

TenantConnection = psycopg.Connection
# Lost or unreachable server, for the API to answer 503 without importing psycopg.
DatabaseUnavailable = psycopg.OperationalError


class DatabaseError(RuntimeError):
    """The database is unusable or a tenant transaction did not complete."""


def _reset(conn: psycopg.Connection) -> None:
    # Drops anything set at session level, including a stray app.tenant.
    conn.execute("RESET ALL")


class Database:
    def __init__(
        self, conninfo: str, *, min_size: int = 1, max_size: int = 10, timeout: float = 5.0
    ) -> None:
        try:
            conninfo_to_dict(conninfo)
        except psycopg.ProgrammingError:
            # libpq's message can quote the string, which may hold the password.
            raise DatabaseError("Invalid database connection string") from None
        self.__pool = ConnectionPool(
            conninfo,
            kwargs={"autocommit": True},  # transactions are always explicit
            min_size=min_size,
            max_size=max_size,
            timeout=timeout,
            check=ConnectionPool.check_connection,
            reset=_reset,
            open=False,
        )
        self.__timeout = timeout

    def open(self) -> None:
        """Connect, and refuse to run as anything but the unprivileged app role."""
        try:
            self.__pool.open(wait=True, timeout=self.__timeout)
            with self.__pool.connection() as conn:
                row = conn.execute(
                    "SELECT session_user = 'app' AND current_user = 'app' "
                    "AND NOT (rolsuper OR rolbypassrls) "
                    "FROM pg_roles WHERE rolname = current_user"
                ).fetchone()
        except PoolTimeout:
            self.close()
            raise DatabaseError("Could not connect to the database") from None
        if row != (True,):
            self.close()
            raise DatabaseError("The application must log in as the unprivileged 'app' role")

    def close(self) -> None:
        self.__pool.close()

    def lookup_api_key(
        self, prefix: str, digest: bytes
    ) -> tuple[UUID, UUID | None, str, str] | None:
        """Call the narrow SECURITY DEFINER function. Use `app.auth.keys.authenticate`."""
        try:
            with self.__pool.connection() as conn:
                return conn.execute(
                    "SELECT tenant_id, bot_id, scope, tenant_status "
                    "FROM public.lookup_api_key(%s, %s)",
                    [prefix, digest],
                ).fetchone()
        except PoolTimeout:
            raise DatabaseError("No database connection available") from None

    @contextmanager
    def tenant(self, tenant_id: UUID) -> Generator[TenantConnection]:
        """One transaction scoped to one tenant: commit on success, roll back on error.

        `tenant_id` must come from authentication, never from request input.
        """
        value = str(UUID(str(tenant_id)))  # rejects None, '' and non-UUIDs
        try:
            with self.__pool.connection() as conn, conn.transaction():
                conn.execute("SELECT set_config('app.tenant', %s, true)", [value])
                yield conn
                # A swallowed SQL error or a manual COMMIT would otherwise look like success.
                if conn.info.transaction_status != TransactionStatus.INTRANS:
                    raise DatabaseError("Tenant transaction was aborted or ended early")
        except PoolTimeout:
            raise DatabaseError("No database connection available") from None
