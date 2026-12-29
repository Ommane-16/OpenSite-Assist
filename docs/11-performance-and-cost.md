# Performance and cost (V2)

## Measured (throwaway database test, 28 Dec 2026)
Setup: 1 vCPU, 3 GB, Postgres 16.16, pgvector 0.8.1, 500,000 synthetic rows in 100 tenants (5,000 each), random vectors, 120 short words per row, RLS forced, default 128 MB shared buffers. **Not** production hardware or real text; embedding and model time excluded.

| Measure | Result |
| --- | --- |
| Exact vector top 30 for one tenant | 9 ms warm, 22 ms first run |
| Keyword top 30 under RLS (no GIN) | 27-39 ms |
| Both in one transaction, 1 client | p50 46 ms, p95 49 ms, about 22/s |
| Both, 10 clients at once | p50 544 ms, p95 625 ms, about 18/s |
| `halfvec(384)` value | 776 bytes |
| Table / indexes | 1.5 GB / 187 MB |

Reading: one core handles 10 retrievals/s with little headroom, and queues badly under bursts. Start with 4 vCPU and load-test. A much larger tenant costs proportionally more per query.

## Targets (p95, unmeasured)
| Measure | Target |
| --- | --- |
| Query embedding | 50 ms |
| Retrieval | 200 ms |
| Refusal or cache hit | 300 ms |
| Model first answer token (from request) | 1.5 s |
| First checked sentence, site / escalated | 2.5 s / 4 s |
| Complete answer, site / escalated | 5 s / 8 s |
| Widget loader / chat UI, gzipped | 5 KB / 25 KB (fail CI above) |
| Ingestion on the pilot VM | at least 20 chunks/s; 500-page site under 10 min at 2 req/s |
| Load | Retrieval 10/s (stubbed model) and real model 1/s for 10 min, errors under 1% |

## Calculated estimates
Assumes 4 model-answered questions per conversation. Groq list prices per million tokens, from its models page as retrieved 27 Dec 2026: 20b $0.17 in / $0.36 out; 120b $0.33 / $0.71. (V2 used $0.075/$0.30 and $0.15/$0.60.)

| Per 1,000 conversations | Cost |
| --- | --- |
| Strict, 20b, 2,500 in + 400 out per question | $2.28 |
| Same with 300 extra reasoning tokens | $2.71 |
| Extra if 20% escalate to 120b (4,000 in + 600 out) | $1.40 |

Hosting, retries and abuse are extra. Vectors for 500,000 chunks: 388 MB, doubled during a model migration; plan 2-5 GB plus backups.

## Provider limits
| Plan (gpt-oss-20b) | Published limit | Meaning at about 2,900 tokens per question |
| --- | --- | --- |
| Free | 10 req/min, 100/day, 8K tokens/min, 200K/day | about 69 questions/day, all tenants |
| Developer | 1K req/min, 250K tokens/min | about **1.4 questions/s** |

The rate-limit page labels its 10/100 table "Developer", but the models page gives the Developer figures above; we read the former as the free table. **Confirm on the account's limits page.** Ten questions per second is not available on these limits, so the peak assumption is now 1/s. The 10/s retrieval load test stays as headroom, with a stubbed model.

## Proposed per-tenant limits
30 chat requests/min (10 per visitor), 2,000 questions/day, daily spend cap $2, 5,000 chunks, 500 pages per crawl, 10 MB per file. Adjust from real usage.
