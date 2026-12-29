# Research notes (checked 28 December 2026; recheck before relying)

| Finding | Source | Confidence |
| --- | --- | --- |
| Groq retired Llama 3.3 70B and 3.1 8B on free/developer tiers, 16 Aug 2026 | https://console.groq.com/docs/deprecations | Vendor |
| gpt-oss-20b $0.17/$0.36, 120b $0.33/$0.71 per million tokens; Developer 1K req/min, 250K tokens/min | https://console.groq.com/docs/models.md | Vendor |
| gpt-oss `reasoning_effort` low/medium/high, default medium; reasoning can be excluded | https://console.groq.com/docs/api-reference | Vendor |
| No inference data retained by default; Zero Data Retention available | https://console.groq.com/docs/your-data | Vendor |
| gpt-oss free limits: 10 req/min, 100/day, 8K tokens/min, 200K/day (table label is ambiguous) | https://console.groq.com/docs/rate-limits.md | Vendor; confirm in account |
| Full-text match is not leakproof, so RLS keeps it off the GIN index | https://www.postgresql.org/message-id/CAGrP7a3PwDYJhPe53yE6pBPPNxk2Ve4n+dPQMS1HcBU6swXYfA@mail.gmail.com | Reproduced here |
| Foreign-key checks are not limited by RLS | Reproduced here, Postgres 16.16 | Measured |
| pgvector 0.8 added iterative scans for filtered HNSW | https://powabase.ai/rag-with-row-level-security/ | Third party |
| FastEmbed 0.10.0: bge-small, arctic xs/s, MiniLM built in; multilingual-e5-small and bge-m3 dense not listed | `list_supported_models()` run here | Measured |
| Crawl4AI Docker API had serious 2026 advisories | https://advisories.gitlab.com/pypi/crawl4ai/GHSA-365w-hqf6-vxfg/ | Advisory database |
| DPDP Rules: 18-month phased compliance from November 2025 | https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2190655 | Government |
| pgvector 0.8.7 fixes CVE-2026-103484 (IVFFlat build overflow) | https://www.postgresql.org/about/news/pgvector-087-released-3392/ | Official |
| Superusers and BYPASSRLS roles bypass RLS; owners do unless forced | https://www.postgresql.org/docs/current//ddl-rowsecurity.html | Official |
| Forced RLS: owner sees no rows without context; BYPASSRLS role can dump | Run here, Postgres 16.16 | Measured |

Not verified: model quality for our content, real latency of the chosen model, widget size, ingestion throughput.
