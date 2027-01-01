import psycopg
import pytest
from psycopg import errors, sql

from .conftest import Connect, Seed

ROLES = ["migrator", "app", "operator", "key_lookup"]
SET_TENANT = "SELECT set_config('app.tenant', %s, true)"


def count(conn: psycopg.Connection, query: sql.SQL) -> int:
    return len(conn.execute(query).fetchall())


TENANTS = sql.SQL("SELECT id FROM tenants")
BOTS = sql.SQL("SELECT id FROM bots")


def test_roles_are_unprivileged(connect: Connect) -> None:
    conn = connect("app")
    rows = conn.execute(
        "SELECT rolname, rolcanlogin, rolsuper OR rolbypassrls OR rolcreaterole "
        "OR rolcreatedb OR rolreplication FROM pg_roles WHERE rolname = ANY(%s)",
        [ROLES],
    ).fetchall()
    assert sorted(rows) == sorted((role, role != "key_lookup", False) for role in ROLES)
    memberships = conn.execute(
        "SELECT r.rolname, g.rolname, m.inherit_option, m.set_option, m.admin_option "
        "FROM pg_auth_members m JOIN pg_roles r ON r.oid = m.member "
        "JOIN pg_roles g ON g.oid = m.roleid WHERE r.rolname = ANY(%s)",
        [ROLES],
    ).fetchall()
    # Only to hand over function ownership: no inherited rights, no granting onwards.
    assert memberships == [("migrator", "key_lookup", False, True, False)]


def test_every_table_is_owned_by_migrator_with_forced_rls(connect: Connect) -> None:
    rows = (
        connect("app")
        .execute(
            "SELECT relname, pg_get_userbyid(relowner), relrowsecurity AND relforcerowsecurity "
            "FROM pg_class WHERE relnamespace = 'public'::regnamespace AND relkind IN ('r', 'p') "
            "AND relname <> 'schema_migrations'"
        )
        .fetchall()
    )
    assert sorted(rows) == [(t, "migrator", True) for t in ("api_keys", "bots", "tenants")]


def test_app_sees_only_its_tenant(connect: Connect, seed: Seed) -> None:
    app = connect("app")
    with app.transaction():
        app.execute(SET_TENANT, [str(seed.tenant_a)])
        assert app.execute(TENANTS).fetchall() == [(seed.tenant_a,)]
        assert app.execute(BOTS).fetchall() == [(seed.bot_a,)]


def test_no_context_means_no_rows_even_on_a_reused_connection(connect: Connect, seed: Seed) -> None:
    app = connect("app")
    assert (count(app, TENANTS), count(app, BOTS)) == (0, 0)
    with app.transaction():
        app.execute(SET_TENANT, [str(seed.tenant_a)])
    assert (count(app, TENANTS), count(app, BOTS)) == (0, 0)


def test_app_cannot_change_another_tenant(connect: Connect, seed: Seed) -> None:
    app = connect("app")
    with app.transaction():
        app.execute(SET_TENANT, [str(seed.tenant_a)])
        other = app.execute("UPDATE bots SET mode = 'hybrid' WHERE id = %s", [seed.bot_b])
        own = app.execute("UPDATE bots SET mode = 'hybrid' WHERE id = %s", [seed.bot_a])
        assert (other.rowcount, own.rowcount) == (0, 1)


@pytest.mark.parametrize(
    "statement",
    [
        "INSERT INTO tenants (name) VALUES ('x')",
        "UPDATE tenants SET status = 'active'",
        "DELETE FROM bots",
        "TRUNCATE bots",
        "UPDATE bots SET tenant_id = gen_random_uuid()",
        "SELECT prefix FROM api_keys",
        "SELECT * FROM schema_migrations",
        "CREATE TABLE x (id int)",
        "ALTER TABLE bots DISABLE ROW LEVEL SECURITY",
        "SET ROLE operator",
    ],
)
def test_app_is_denied(connect: Connect, statement: str) -> None:
    with pytest.raises(errors.InsufficientPrivilege):
        connect("app").execute(statement.encode())


@pytest.mark.parametrize("role", ["operator", "migrator"])
def test_key_cannot_reference_another_tenants_bot(connect: Connect, seed: Seed, role: str) -> None:
    conn = connect("operator")
    if role == "migrator":  # even a superuser, who skips RLS, is stopped by the key
        conn.execute("RESET SESSION AUTHORIZATION")
    with pytest.raises(errors.ForeignKeyViolation):
        conn.execute(
            "INSERT INTO api_keys (tenant_id, bot_id, type, prefix, hash) "
            "VALUES (%s, %s, 'public', 'x', '')",
            [seed.tenant_a, seed.bot_b],
        )


@pytest.mark.parametrize(("key_type", "scope"), [("public", None), ("secret", None)])
def test_key_shape_is_checked(
    connect: Connect, seed: Seed, key_type: str, scope: str | None
) -> None:
    with pytest.raises(errors.CheckViolation):
        connect("operator").execute(
            "INSERT INTO api_keys (tenant_id, type, scope, prefix, hash) "
            "VALUES (%s, %s, %s, 'x', '')",
            [seed.tenant_a, key_type, scope],
        )


def test_operator_manages_all_tenants(connect: Connect, seed: Seed) -> None:
    operator = connect("operator")
    assert count(operator, TENANTS) == 2
    paused = operator.execute("UPDATE tenants SET status = 'paused'")
    revoked = operator.execute("UPDATE api_keys SET revoked_at = now()")
    assert (paused.rowcount, revoked.rowcount) == (2, 2)


@pytest.mark.parametrize(
    "statement",
    ["SELECT hash FROM api_keys", "DELETE FROM tenants", "UPDATE bots SET theme = '{}'"],
)
def test_operator_is_denied(connect: Connect, statement: str) -> None:
    with pytest.raises(errors.InsufficientPrivilege):
        connect("operator").execute(statement.encode())


def test_key_lookup_reads_keys_only(connect: Connect, seed: Seed) -> None:
    lookup = connect("key_lookup")
    assert len(lookup.execute("SELECT tenant_id, hash FROM api_keys").fetchall()) == 2
    for statement in (b"SELECT * FROM bots", b"SELECT name FROM tenants", b"DELETE FROM api_keys"):
        with pytest.raises(errors.InsufficientPrivilege):
            lookup.execute(statement)


def test_table_owner_is_bound_by_rls(connect: Connect, seed: Seed) -> None:
    assert count(connect("migrator"), TENANTS) == 0
