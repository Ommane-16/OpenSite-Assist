"""Apply plain SQL migrations in order (ADR-014): `python -m app.db.migrate`."""

import hashlib
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import psycopg

FILE_NAME = re.compile(r"(\d{4})_[a-z0-9_]+\.sql")
LOCK_ID = 7_316_001  # advisory lock: one migration run at a time


class MigrationError(RuntimeError):
    pass


@dataclass(frozen=True)
class Migration:
    version: int
    name: str
    sql: bytes

    @property
    def checksum(self) -> str:
        return hashlib.sha256(self.sql).hexdigest()


def discover(directory: Path) -> list[Migration]:
    found: dict[int, Migration] = {}
    for path in sorted(directory.glob("*.sql")):
        match = FILE_NAME.fullmatch(path.name)
        if not match:
            raise MigrationError(f"Bad migration file name: {path.name}")
        version = int(match[1])
        if version in found:
            raise MigrationError(f"Duplicate migration version: {match[1]}")
        # Normalised so that a Windows checkout has the same checksum.
        sql = path.read_bytes().replace(b"\r\n", b"\n")
        found[version] = Migration(version, path.name, sql)
    if not found:
        raise MigrationError(f"No migrations in {directory}")
    return [found[version] for version in sorted(found)]


def migrate(conninfo: str, directory: Path) -> list[str]:
    """Apply pending migrations, each in its own transaction, and return their names."""
    migrations = discover(directory)
    with psycopg.connect(conninfo, autocommit=True) as conn:
        row = conn.execute("SELECT current_user").fetchone()
        if row is None or row[0] != "migrator":
            raise MigrationError("Migrations must run as the migrator role")
        conn.execute("SELECT pg_advisory_lock(%s)", [LOCK_ID])
        conn.execute(
            "CREATE TABLE IF NOT EXISTS public.schema_migrations ("
            "version integer PRIMARY KEY, name text NOT NULL, checksum text NOT NULL, "
            "applied_at timestamptz NOT NULL DEFAULT now())"
        )
        applied = conn.execute(
            "SELECT name, checksum FROM public.schema_migrations ORDER BY version"
        ).fetchall()
        # Applied history must be exactly the start of the files on disk.
        for index, (name, checksum) in enumerate(applied):
            current = migrations[index] if index < len(migrations) else None
            if current is None or (current.name, current.checksum) != (name, checksum):
                raise MigrationError(f"Applied migration was changed, removed or reordered: {name}")
        pending = migrations[len(applied) :]
        for migration in pending:
            with conn.transaction():
                conn.execute(migration.sql)
                conn.execute(
                    "INSERT INTO public.schema_migrations (version, name, checksum) "
                    "VALUES (%s, %s, %s)",
                    [migration.version, migration.name, migration.checksum],
                )
        return [migration.name for migration in pending]


def main() -> None:
    conninfo = os.environ.get("APP_MIGRATION_DATABASE_URL")
    if not conninfo:
        sys.exit("Set APP_MIGRATION_DATABASE_URL to a connection string for the migrator role.")
    try:
        names = migrate(conninfo, Path("migrations"))
    except MigrationError as exc:
        sys.exit(str(exc))
    print("\n".join(f"applied {name}" for name in names) or "nothing to apply")


if __name__ == "__main__":
    main()
