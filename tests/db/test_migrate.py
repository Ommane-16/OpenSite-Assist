import shutil
from pathlib import Path

import psycopg
import pytest

from app.db.migrate import MigrationError, discover, migrate

from .conftest import MIGRATIONS


@pytest.fixture
def copy(tmp_path: Path) -> Path:
    return Path(shutil.copytree(MIGRATIONS, tmp_path / "migrations"))


def test_applies_in_order_once(migrator_url: str) -> None:
    names = [migration.name for migration in discover(MIGRATIONS)]

    assert migrate(migrator_url, MIGRATIONS) == names
    assert migrate(migrator_url, MIGRATIONS) == []


def test_line_endings_do_not_change_checksum(migrator_url: str, copy: Path) -> None:
    migrate(migrator_url, copy)
    for path in copy.glob("*.sql"):
        path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))

    assert migrate(migrator_url, copy) == []


@pytest.mark.parametrize("change", ["edit", "remove", "insert_earlier"])
def test_rejects_rewritten_history(migrator_url: str, copy: Path, change: str) -> None:
    migrate(migrator_url, copy)
    first = copy / "0001_tables.sql"
    if change == "edit":
        first.write_text(first.read_text() + "-- edited\n")
    elif change == "remove":
        first.unlink()
    else:
        (copy / "0000_early.sql").write_text("SELECT 1;")

    with pytest.raises(MigrationError, match="changed, removed or reordered"):
        migrate(migrator_url, copy)


def test_failed_migration_leaves_nothing_behind(
    empty_db: str, migrator_url: str, copy: Path
) -> None:
    (copy / "0003_broken.sql").write_text("CREATE TABLE half (id int); SELECT 1 / 0;")

    with pytest.raises(psycopg.errors.DivisionByZero):
        migrate(migrator_url, copy)

    with psycopg.connect(empty_db) as conn:
        assert conn.execute("SELECT to_regclass('half')").fetchone() == (None,)
        assert conn.execute("SELECT max(version) FROM schema_migrations").fetchone() == (2,)


def test_refuses_any_other_role(empty_db: str) -> None:
    with pytest.raises(MigrationError, match="migrator"):
        migrate(empty_db, MIGRATIONS)


@pytest.mark.parametrize("names", [["1_short.sql"], ["0001_a.sql", "0001_b.sql"], []])
def test_rejects_bad_file_sets(tmp_path: Path, names: list[str]) -> None:
    for name in names:
        (tmp_path / name).write_text("SELECT 1;")

    with pytest.raises(MigrationError):
        discover(tmp_path)
