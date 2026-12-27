# Requirements

- One script tag or a server-side API.
- Strict mode: cited answers from tenant content, otherwise a fallback.
- Hybrid mode: tenant content first, then a shared universal KB. Unsourced model knowledge is off by default.
- No tenant can read another's content, config, cache or logs.
- Ingest sitemap/URL crawls and PDF, DOCX, Markdown and text files.
- Low size, latency, cost and operational effort.

## Targets (proposed, unmeasured)
| Measure (p95) | Target |
| --- | --- |
| Model first answer token | under 1.5 s |
| First verified sentence, site path | under 2.5 s |
| First verified sentence, escalated | under 4 s |
| Refusal without LLM call | under 300 ms |
| Widget loader / chat UI, gzipped | under 5 KB / 25 KB |

## Sizing assumption
Up to 100 tenants, about 5,000 chunks each, under 10 questions per second.

## Non-goals
Promising zero hallucination, review mining, price monitoring, multi-site aggregation, model tools.
