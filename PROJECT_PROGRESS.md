# Project progress

Objective, architecture and decisions: see [README](README.md), [architecture](docs/02-architecture.md), [decisions](docs/decisions/README.md).

## Current phase
1a Platform foundation ([plan](docs/phases/phase-1-platform-foundation.md)).

- [x] 1. Skeleton, config, health check, CI (CI not yet run on GitHub)
- [x] 2. Migrations, roles, tables, policies, composite keys (tested on Postgres 17.12)
- [x] 3. Tenant context (`app.db.Database.tenant()`, synchronous pool)
- [x] 4. Secret keys, lookup function, operator CLI
- [ ] 5. Config endpoint, errors, logging
- [ ] 6. Compose file, run instructions, docs

## Decisions
- ADR-001, 002, 010, 014, 015 accepted 30 December 2026.
- Backup role (ADR-015): Phase 5. Worker role: 1b, with the worker.
- `bots.general_knowledge` defaults to off until ADR-008 is accepted.

## Carried into later steps
- All queries go through `Database.tenant()`. From async code, call it in a thread pool.
- Step 5: get the tenant only from `app.auth.keys.authenticate()`. Refuse `paused` (403), enforce key scope and, for bot-bound keys, the bot.
- Step 5: map `DatabaseError` and query errors to the API error format.
- Phase 4: public keys (the lookup returns secret keys only).
- Step 5: bump `bots.config_version` on every config change.

## Known issues
- README links to `CHANGES-v2.md`, which was removed.

## Next task
Step 5 of the Phase 1 plan: config endpoint, errors, logging.
