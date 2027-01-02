# Project progress

Objective, architecture and decisions: see [README](README.md), [architecture](docs/02-architecture.md), [decisions](docs/decisions/README.md).

## Current phase
1a Platform foundation ([plan](docs/phases/phase-1-platform-foundation.md)).

- [x] 1. Skeleton, config, health check, CI (CI not yet run on GitHub)
- [x] 2. Migrations, roles, tables, policies, composite keys (tested on Postgres 17.12)
- [x] 3. Tenant context (`app.db.Database.tenant()`, synchronous pool)
- [x] 4. Secret keys, lookup function, operator CLI
- [x] 5. Config endpoint (including `theme`), errors, logging
  - Phase 4 widget: render `title` and `greeting` as text, never HTML.
- [ ] 6. Compose file, run instructions, docs: written; not yet run in Docker (the CI `compose` job does that)

## Decisions
- ADR-001, 002, 010, 014, 015 accepted 30 December 2026.
- Backup role (ADR-015): Phase 5. Worker role: 1b, with the worker.
- `bots.general_knowledge` defaults to off until ADR-008 is accepted.

## Carried into later steps
- All queries go through `Database.tenant()`. From async code, call it in a thread pool.
- Phase 4: public keys (the lookup returns secret keys only).

## Known issues
- None recorded.

## Next task
Push and check that both CI jobs pass. Then mark step 6 and Phase 1a complete, and plan Phase 1b.
