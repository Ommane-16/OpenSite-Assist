# Project progress

Objective, architecture and decisions: see [README](README.md), [architecture](docs/02-architecture.md), [decisions](docs/decisions/README.md).

## Current phase
1a Platform foundation ([plan](docs/phases/phase-1-platform-foundation.md)).

- [x] 1. Skeleton, config, health check, CI (CI not yet run on GitHub)
- [x] 2. Migrations, roles, tables, policies, composite keys (tested on Postgres 17.12)
- [ ] 3. Tenant context
- [ ] 4. Keys, lookup function, CLI
- [ ] 5. Config endpoint, errors, logging
- [ ] 6. Compose file, run instructions, docs

## Decisions
- ADR-001, 002, 010, 014, 015 accepted 30 December 2026.
- Backup role (ADR-015): Phase 5. Worker role: 1b, with the worker.
- `bots.general_knowledge` defaults to off until ADR-008 is accepted.

## Carried into later steps
- Step 3: set `app.tenant` per transaction; the app pool logs in as `app`.
- Step 4: create the lookup function owned by `key_lookup`. `migrator` needs permission to hand it over (bootstrap change), and `PUBLIC` execute must be revoked.
- Step 5: bump `bots.config_version` on every config change.

## Known issues
- README links to `CHANGES-v2.md`, which was removed.

## Next task
Step 3 of the Phase 1 plan: tenant context.
