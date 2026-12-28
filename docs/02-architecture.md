# Architecture (V2, Proposed)

A modular monolith: one codebase, an API process and a worker process, one PostgreSQL with pgvector.

```mermaid
flowchart LR
  W[Widget on client site] -->|session token, SSE| P[TLS proxy]
  S[Client backend] -->|secret key| P
  O[Operator CLI] --> P
  P --> A[API process]
  A --> E[Embedder, in process]
  A -->|app role, RLS| DB[(PostgreSQL + pgvector)]
  A --> L[LLM adapter] --> G[Hosted model]
  R[Worker process] -->|worker role, RLS| DB
  R -->|egress filter| N[Client websites]
```

## Components
| Module | Owns | Must not |
| --- | --- | --- |
| `auth` | Keys, session tokens, limits | Trust a tenant ID from a request |
| `tenants` | Config, deletion | |
| `ingest` (worker) | Fetch, parse, chunk, embed, publish | Call the LLM |
| `retrieval` | The only reader of chunks and products | Run without tenant context |
| `policy` | Routing, gating, mode rules | |
| `generation` | The only LLM caller; tag parsing; grounding check | Read the database directly |
| `api` | HTTP, SSE, errors | Hold business rules |

## Chat data flow
```mermaid
sequenceDiagram
  participant V as Widget
  participant A as API
  participant D as Database
  participant M as Model
  V->>A: question + session token
  A->>A: authenticate, limit, route
  A->>A: embed standalone query
  A->>D: tenant search (vector + keyword)
  alt gate fails in Strict
    A-->>V: fallback (no model call)
  else
    A->>M: rules, passages, question
    M-->>A: tag, then sentences
    A->>A: check each sentence
    A-->>V: checked sentences, then sources
  end
  A->>D: redacted message, usage
```

## Deployment
One VM with Docker Compose: `proxy`, `api`, `worker`, `postgres`. Start at 4 vCPU / 8 GB (proposed; see measurements in 11). Give the worker a CPU limit so ingestion cannot starve chat. Nightly off-site encrypted backups plus WAL archiving if the 24 h loss target tightens. Staging is a second small stack. Database has no public port.

The API runs embedding in a thread pool so it does not block streaming. In-process rate-limit counters work only with **one** API process; before adding a second, move counters to Postgres or Redis.

## Scale-out triggers
| Signal | Action |
| --- | --- |
| Retrieval p95 over 200 ms | Add CPU; then partition or HNSW for large tenants |
| CPU contention with ingestion | Move worker to its own VM |
| Availability promise above 99.5% | Managed Postgres with standby, two API instances |
| Vector search still the bottleneck | Evaluate a dedicated vector store (new decision record) |
