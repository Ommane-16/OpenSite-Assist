# Phase 1: Platform foundation (roadmap 1a)

Status: **in progress**, see [progress](../../PROJECT_PROGRESS.md).

## Objective
A running service in which every request is tied to one tenant and the database enforces that boundary.

## Scope
| In | Out (later phase) |
| --- | --- |
| Project layout, config, dependency lock | Crawling, uploads, chunks (1b) |
| Migrations, roles (`migrator`, `app`, `operator`, key lookup), forced RLS | Embeddings, retrieval, LLM (2) |
| `tenants`, `bots`, `api_keys` | Products (table in 1b) |
| Secret-key authentication with `chat`/`admin` scope | Public keys, sessions, widget, rate limits (4) |
| Operator CLI: create/pause tenant, issue/revoke key | Jobs and worker (1b) |
| `GET /health`, `GET/PATCH /v1/config` | Admin dashboard |
| Error format, structured logs without secrets | |
| Tests, CI, Docker Compose | |

## Approach
Python 3.12, FastAPI, psycopg 3 with a connection pool, plain SQL migrations, pytest, ruff, pyright, uv. No ORM.

    src/app/{api,auth,tenants,db}/   migrations/   tests/

Steps, each ending with passing tests:
1. Skeleton, config, health check, CI.
2. Migrations, roles, tables, policies, composite keys.
3. Tenant context: the only way to get a query connection.
4. Keys (random, stored hashed), lookup function, CLI.
5. Config endpoint, errors, logging.
6. Compose file, run instructions, docs.

## Dependencies
Approval of ADR-001, 002, 010, 014 and 015 (given 30 December 2026; backup role deferred to Phase 5). Postgres with a superuser for setup. None of the open product questions blocks this phase.

## Deliverables
Code, migrations, CLI, test suite, CI workflow, Compose file, run guide, updated docs.

## Acceptance criteria
| # | Criterion |
| --- | --- |
| 1 | Clean database to running service with documented commands |
| 2 | Tenant A cannot read, change or reference tenant B's rows |
| 3 | No tenant context returns no rows and no error, including on a reused connection |
| 4 | App role is not owner or superuser and cannot bypass RLS |
| 5 | Missing, wrong and revoked keys get 401; paused tenant gets 403 |
| 6 | A tenant ID in a request body or query is never used |
| 7 | No key or secret appears in logs or the database in plain text |
| 8 | CI passes: lint, types, tests on a real Postgres (not mocks) |
| 9 | Operator role can create and list tenants; `app` cannot |
| 10 | A `chat`-scoped key cannot change config |

## Open decisions for this phase
| Question | Proposed default |
| --- | --- |
| Postgres version | 17 with pgvector 0.8.7+ in Compose and CI; code also tested on 16 |
| Tenant and row IDs | UUID |
| Bots per tenant | Schema allows several; product exposes one |
| Who creates tenants | Operator CLI only |
| Repository host for CI | GitHub Actions |

## Checked before planning
On Postgres 16.16: an owner-run lookup function returned no rows under forced RLS; a plain `::uuid` cast of the tenant setting errored after a prior transaction; a separate function-owner role and `nullif` fixed both.
