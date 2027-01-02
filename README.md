# RAG Chatbot Platform

Multi-tenant, embeddable chatbot with two modes: **Strict Site** (tenant content only) and **Hybrid / Universal** (tenant content plus a shared knowledge base).

**Status: Phase 1a, steps 1 to 5 of 6 done; step 6 (Compose) is written and awaits its first Docker run.**

| Document | Contents |
| --- | --- |
| [Requirements](docs/01-requirements.md) | Goals, constraints, targets |
| [Architecture](docs/02-architecture.md) | Stack, data, APIs, security |
| [RAG workflows](docs/03-rag-workflows.md) | Retrieval, gating, streaming, ingestion |
| [Features](docs/04-features.md) | Must-have and later |
| [Roadmap](docs/05-roadmap.md) | Phases, exit criteria, tests |
| [Open questions](docs/06-open-questions.md) | What to settle next |
| [Decisions](docs/decisions/README.md) | Decision log |
| [Research](docs/research/notes.md) | Findings and sources |
| [Ideas](docs/ideas/backlog.md) | Unvetted ideas |
| [Technology](docs/07-technology.md) | Alternatives and trade-offs |
| [Security](docs/08-security.md) | Isolation and threats |
| [Data and API](docs/09-data-and-api.md) | Schema and contracts |
| [Ingestion](docs/10-ingestion.md) | Crawl, index, recovery |
| [Performance and cost](docs/11-performance-and-cost.md) | Measured, targets, estimates |
| [Testing](docs/12-testing.md) | Datasets and acceptance gates |
| [Approval review](docs/approval-review.md) | What is ready to approve |
| [Phase 1 plan](docs/phases/phase-1-platform-foundation.md) | Platform foundation |

## Run with Docker
Needs Docker with Compose v2. Copy `.env.example` to `.env` and set the four passwords, then:

```sh
docker compose up -d --build
curl http://127.0.0.1:8000/health
```

This creates the roles, applies migrations and starts the API on `127.0.0.1:8000` only (no TLS yet). Operator commands:

```sh
docker compose run --rm admin tenant create "Acme"
docker compose run --rm admin bot create --tenant <tenant-id>
docker compose run --rm admin key create --tenant <tenant-id> --scope admin
```

Then call the [config API](#config-api) with that key.

- Logs: `docker compose logs -f api`. Stop: `docker compose down`.
- `docker compose down -v` also **deletes the database**.
- After an update, run `docker compose up -d --build` again; new migrations apply first.
- Changing `POSTGRES_PASSWORD` in `.env` does not change an existing database. The other three passwords are re-applied on every `up`.

## Run without Docker
Needs [uv](https://docs.astral.sh/uv/) and Python 3.12.

```sh
uv sync --locked
uv run uvicorn app.main:create_app --factory --reload   # GET http://127.0.0.1:8000/health
```

Checks: `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright`, `uv run pytest`.

| Variable | Values | Default |
| --- | --- | --- |
| `APP_ENV` | `development`, `test`, `production` | `development` |
| `APP_LOG_LEVEL` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` | `INFO` |
| `APP_DATABASE_URL` | connection string for the `app` role | unset: no database pool |
| `APP_DATABASE_POOL_MAX_SIZE` | 1 to 100 | `10` |

Set them in the shell; `.env` files are not loaded.

## Database
Needs PostgreSQL 17 (tests also pass on 16). Create an empty database, then run once as a superuser:

```sh
psql "postgresql://postgres@localhost/opensite" -v ON_ERROR_STOP=1 -f setup/bootstrap.sql
```

In `psql`, set passwords with `\password migrator`, `\password app` and `\password operator`. Then migrate from the repository root:

```sh
APP_MIGRATION_DATABASE_URL=postgresql://migrator@localhost/opensite uv run python -m app.db.migrate
```

Supply the password through `PGPASSWORD` or a `.pgpass` file.

Database tests need `TEST_DATABASE_URL`, a superuser connection to a **throwaway** server (they create roles and databases) that lets `app`, `operator` and `migrator` log in without a password (`trust`). Without it they are skipped, except in CI.

## Operator CLI
Set `APP_OPERATOR_DATABASE_URL` to a connection string for the `operator` role.

```sh
uv run opensite-admin tenant create "Acme"        # also: tenant list, tenant pause <id>
uv run opensite-admin bot create --tenant <id>    # also: bot list --tenant <id>
uv run opensite-admin key create --tenant <id> --scope admin   # or chat; optional --bot <id>
uv run opensite-admin key list --tenant <id>
uv run opensite-admin key revoke <key-id>
```

A key is shown once. To rotate, create a new one, switch to it, then revoke the old one.

Upgrading an existing database: run `setup/bootstrap.sql` again before migrating.

## Config API
With `APP_DATABASE_URL` set and the server running:

```sh
curl -H "Authorization: Bearer $KEY" http://127.0.0.1:8000/v1/config
```

Fields, errors and request IDs are described in [data and API](docs/09-data-and-api.md). Logs are JSON lines on stderr.

## How we work
- These files are the source of truth from now on; the earlier blueprint document is a snapshot.
- Change plans on a branch and review before merging.
- A decision is **Proposed** until the team marks it **Accepted**.
- Never commit secrets or client data.
