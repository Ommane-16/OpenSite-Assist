-- Run once per database as a superuser, before migrating. Safe to run again.
-- No passwords here: set them afterwards with psql's \password.
-- The backup role (ADR-015) is deferred to Phase 5 and is deliberately not created.

DO $$
DECLARE
    role_name text;
BEGIN
    FOREACH role_name IN ARRAY ARRAY['migrator', 'app', 'operator', 'key_lookup'] LOOP
        IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = role_name) THEN
            EXECUTE format('CREATE ROLE %I', role_name);
        END IF;
        EXECUTE format(
            'ALTER ROLE %I %s NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS',
            role_name,
            CASE WHEN role_name = 'key_lookup' THEN 'NOLOGIN' ELSE 'LOGIN' END
        );
    END LOOP;

    -- Lets migrator hand the lookup function to key_lookup. It inherits none of its rights.
    GRANT key_lookup TO migrator WITH INHERIT FALSE, SET TRUE;

    EXECUTE format('ALTER DATABASE %I OWNER TO migrator', current_database());
    EXECUTE format('REVOKE ALL ON DATABASE %I FROM PUBLIC', current_database());
    EXECUTE format('GRANT CONNECT ON DATABASE %I TO app, operator', current_database());
END
$$;

REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO app, operator, key_lookup;
