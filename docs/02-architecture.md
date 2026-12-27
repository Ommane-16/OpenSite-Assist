# Architecture

Modular monolith: API process and worker process, one PostgreSQL with pgvector.

| Layer | Choice |
| --- | --- |
| Backend | Python, FastAPI, server-sent events |
| Data, vectors, keywords, jobs | PostgreSQL, pgvector 0.8+, full-text search, `SKIP LOCKED` |
| Embeddings | FastEmbed; bge-small-en-v1.5 (multilingual-e5-small if needed) |
| LLM | Groq gpt-oss-20b behind an adapter; gpt-oss-120b for Hybrid if needed |
| Crawl and parse | HTTP client, trafilatura, extruct, pypdf, python-docx |
| Widget | TypeScript, Shadow DOM |
| Hosting | Docker Compose on one VM, off-site backups |

Modules: `auth`, `tenants`, `ingest`, `retrieval`, `policy`, `generation`, `api`.

## Data
`tenants`, `bot_configs`, `api_keys`, `sources`, `documents`, `chunks`, `universal_documents`, `universal_chunks`, `products`, `jobs`, `conversations`, `messages`, `usage_events`.

Chunks carry `tenant_id`, `embedding halfvec(384)`, `embedding_model_version`, nullable `embedding_next`, and a text-search vector. Universal content carries owner, review date and KB version.

## API
`POST /v1/sessions`, `POST /v1/chat`, `POST /v1/feedback`, `POST|DELETE /v1/sources`, `GET /v1/jobs/{id}`, `GET|PATCH /v1/config`.

## Isolation and security
- Forced row-level security; app role is not owner or superuser; `SET LOCAL` per transaction.
- Tenant comes from the key, never the request body.
- Public keys: origin check, short sessions, rate limits, spend cap, pause switch.
- Crawler: verified domains, private IP blocking on every redirect, isolated worker.
- Sanitised output; CSP on our pages; publish the directives client sites need.
- Redact emails, phone and card numbers before logging.
- Exact-match cache keyed by tenant, config, KB, universal KB, prompt and model versions.

## Widget
Loader draws a button; chat UI prefetches on idle (not on data-saver) or loads on click. Loading, offline, rate-limited and retry states; request IDs prevent duplicate retries.

## Scaling rules
Start with exact vector search filtered by tenant. Add HNSW to the universal KB first, only when measured. Alert on p95 retrieval latency (start at 200 ms).
