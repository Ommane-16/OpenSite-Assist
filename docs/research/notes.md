# Research notes (checked 28 December 2026; recheck before relying)

| Finding | Source | Confidence |
| --- | --- | --- |
| Groq retired Llama 3.3 70B and 3.1 8B on free/developer tiers, 16 Aug 2026 | https://console.groq.com/docs/deprecations | Vendor |
| gpt-oss-20b $0.075/$0.30, 120b $0.15/$0.60 per million tokens | https://console.groq.com/docs/models.md | Vendor |
| gpt-oss `reasoning_effort` low/medium/high, default medium; reasoning can be excluded | https://console.groq.com/docs/api-reference | Vendor |
| No inference data retained by default; Zero Data Retention available | https://console.groq.com/docs/your-data | Vendor |
| Free tier about 30 req/min, 1,000/day, 8K tokens/min, 200K/day | https://raw.githubusercontent.com/RitOnchain/awesome-free-ai-apis/master/providers/groq.md | Third party |
| Full-text match is not leakproof, so RLS keeps it off the GIN index | https://www.postgresql.org/message-id/CAGrP7a3PwDYJhPe53yE6pBPPNxk2Ve4n+dPQMS1HcBU6swXYfA@mail.gmail.com | Reproduced here |
| Foreign-key checks are not limited by RLS | Reproduced here, Postgres 16.16 | Measured |
| pgvector 0.8 added iterative scans for filtered HNSW | https://powabase.ai/rag-with-row-level-security/ | Third party |
| FastEmbed 0.10.0: bge-small, arctic xs/s, MiniLM built in; multilingual-e5-small and bge-m3 dense not listed | `list_supported_models()` run here | Measured |
| Crawl4AI Docker API had serious 2026 advisories | https://advisories.gitlab.com/pypi/crawl4ai/GHSA-365w-hqf6-vxfg/ | Advisory database |
| DPDP: most operative duties start 13 May 2027 | https://dpdpact.net/dpdp-rules-2025 | Third party; get legal advice |

Not verified: model quality for our content, real latency of the chosen model, widget size, ingestion throughput.
