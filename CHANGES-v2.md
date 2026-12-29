# Version 2 change summary

## Fixed (V1 was wrong or unsafe)
| V1 | V2 | Why |
| --- | --- | --- |
| Full-text search assumed indexed under RLS | Tenant filter and scan | Index is not used (measured) |
| Simple tenant keys | Composite tenant foreign keys | A cross-tenant reference was possible (measured) |
| multilingual-e5-small listed as a drop-in | Needs custom registration; compare with built-in MiniLM | Not in FastEmbed's list |
| Cache keyed on the query | Only standalone turns cached | Follow-ups could get another context's answer |
| Reasoning settings unspecified | Low effort, reasoning excluded | Default is medium and adds delay and tokens |
| 12-14 week estimate | Relative sizes, no dates | Team capacity unknown |
| Keyword query unspecified | Terms OR-ed | All-terms matching misses natural questions |

## Added
Confirmed vs assumed requirements; technology comparison; diagrams; database relationships and API contract; threat table; ingestion failure handling and mass-deletion guard; measured, target and estimated performance; acceptance gates; risk register; ADR 008-013.

## Changed (needs approval)
Hybrid may use labelled model knowledge by default, so it no longer depends on a universal KB.

## Retained
Vision and both modes; Postgres + pgvector monolith with RLS; one pipeline; local embeddings; hosted model behind an adapter; gating on similarity; refusal tags; sentence-level grounding check; product path; delta sync; redaction, CSP, CI gates; no reranker or semantic cache at first.

## Rejected
| Option | Reason |
| --- | --- |
| Marking the full-text function leakproof | Weakens security database-wide |
| Search function bypassing RLS, now | Not needed at this scale; more privileged code |
| Separate vector database, Redis, queue, microservices | No measured need |
| LangChain or LlamaIndex | Little benefit for a short, auditable pipeline |
| Runtime model-as-judge verification | Extra latency and cost; itself unverified |
| Stealth crawling | Bypasses site owners' protections |
