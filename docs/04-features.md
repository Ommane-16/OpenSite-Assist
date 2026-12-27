# Features

First release: a Strict Mode pilot for one shop, in English. Hybrid follows before general release.

| Priority | Must-have | Effort | Depends on |
| --- | --- | --- | --- |
| 1 | Isolation, keys, limits, spend cap, pause | Medium | Schema |
| 2 | Crawl, upload, delta sync, delete | Medium | 1 |
| 3 | Cited answers, tags, grounding, short history | Medium | 2 |
| 4 | Structured product queries | High | 2 |
| 5 | Test set, CI gates, injection suite | Medium | Real content |
| 6 | Widget, preview, onboarding by command line | Medium | 1, 3 |
| 7 | Redacted logs, monitoring, feedback, unanswered list | Low | 3 |
| 8 | Tested backups, tenant data deletion | Low | 1 |
| 9 | Hybrid with curated universal KB | Medium | 3, KB owner |

| When | Later |
| --- | --- |
| Clients are live | Dashboard, branding, rollback screen, auto failover, usage reports |
| Measurements show need | Reranker, HNSW, semantic cache, per-tenant thresholds |
| A client pays | Shop connectors, multilingual, handoff, billing, multiple bots, voice |
