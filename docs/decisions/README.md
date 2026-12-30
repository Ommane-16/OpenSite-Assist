# Decision records

ADR-001, 002, 010, 014 and 015 are **Accepted** (project owner, 30 December 2026). All others are **Proposed**. Only the team marks a decision Accepted.

| ID | Decision | Why | Cost of it | Revisit when |
| --- | --- | --- | --- | --- |
| 001 | Modular monolith, one Postgres | Least to operate; RLS | Single failure domain | Triggers in 02 |
| 002 | One pipeline, two policies | No duplicate code | Policy layer must be tested per mode | - |
| 003 | Local small embeddings | Size, cost | English-only default | Languages or recall require |
| 004 | Hosted open-weight LLM behind adapter | Latency, price | External processor, churn | Price, privacy, retirement |
| 005 | Gate on similarity, not RRF | RRF reflects rank only | Needs calibration | - |
| 006 | Product query path; table from Phase 1 | Assumed shop | Extra rules to maintain | A1 false |
| 007 | No reranker or semantic cache yet | Complexity, wrong-answer risk | Some quality and speed | Tests show need |
| 008 | **New:** Hybrid may use labelled model knowledge | C2 allows it; more useful; no KB dependency | Residual risk of wrong general claims | Hybrid tests fail |
| 009 | **New:** No full-text index on tenant chunks | GIN unused under RLS; measured speed is adequate | Linear keyword cost | Retrieval p95 over 200 ms. Options: partitioning, or a tenant-checking `SECURITY DEFINER` search function |
| 010 | **New:** Composite tenant foreign keys | Foreign keys bypass RLS | Wider keys | - |
| 011 | **New:** Exact vector search per tenant first | Full recall, 9-22 ms measured at 5,000 chunks | Linear | Large tenants; then HNSW with iterative scans |
| 012 | **New:** Cache only standalone turns | Same words can mean different things mid-conversation | Fewer hits | - |
| 013 | **New:** Check and release sentence by sentence | Cannot retract streamed text | Later first sentence | Latency spike fails |
| 014 | Plain SQL migrations with a small runner | Roles, policies and functions are raw SQL anyway | We maintain the runner | Schema changes become hard to manage (then Alembic) |
| 015 | Separate operator and backup roles | Forced RLS binds the owner | Two more roles to manage | - |

## Approval status
| Status | ADRs |
| --- | --- |
| Accepted, 30 December 2026 | 001, 002, 010, 014, 015 (backup role built in Phase 5) |
| Ready for approval | 005, 007, 009, 012 |
| Ready with a condition | 003 (English only) · 006 (product queries built only if the pilot is a shop; no comparison view in the pilot) · 008 (owner approves; client-specific rule in 03) · 011 (retest on real data) |
| Needs investigation | 004 (provider, price, limits; the adapter itself is fine) · 013 (latency spike) |
