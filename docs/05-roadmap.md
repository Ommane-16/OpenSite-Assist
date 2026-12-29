# Roadmap (V2, Proposed)

No dates or week counts until team size and availability are known. Size is relative: S, M, L.

**Proposed change:** split phase 1 into **1a Platform foundation** ([plan](phases/phase-1-platform-foundation.md)) and **1b Ingestion**. Phase 0 runs alongside 1a and must finish before 1b.

```mermaid
flowchart LR
  P0[0 Decide] --> P1[1 Data and ingestion] --> P2[2 Answering] --> P3[3 Products] --> P4[4 Widget and admin] --> P5[5 Harden and pilot] --> P6[6 Hybrid]
```

| Phase | Size | Deliverables | Tests | Done when |
| --- | --- | --- | --- | --- |
| 0 Decide | S | Answers to 06; pilot content; labelled set; embedding bake-off; model latency spike (throwaway) | Set reviewed by client | Assumptions A1-A6 resolved |
| 1 Data and ingestion | L | Schema with products, roles, RLS, crawl/upload, delta sync, job handling | Isolation, SSRF, parser, deletion | Pilot site ingests; blockers pass |
| 2 Answering | L | Retrieval, gate, tags, grounding, citations, chat API, adapter with second provider, cache | Retrieval, refusal, injection | Strict gates in 12 met |
| 3 Products (only if pilot is a shop) | M | Intent rules, filter/sort queries, price freshness | Product set | 100% on parsed queries |
| 4 Widget and admin | M | Sessions, widget, preview, config by CLI, limits, feedback | Size, CSP, accessibility | New site live in under 1 h |
| 5 Harden and pilot | M | Monitoring, alerts, backups, restore drill, runbook, DPDP/legal review if applicable | Load, restore, security review | Pilot sign-off |
| 6 Hybrid | M | General-knowledge segments and labels, escalation; universal KB only if owned | Hybrid set | Hybrid gates met, Strict unchanged |

Dependencies: evaluation set before tuning; schema before everything; products table (1) before product queries (3); Strict gates before Hybrid. Hybrid is required for general availability but not for the pilot. It no longer depends on having a universal KB.
