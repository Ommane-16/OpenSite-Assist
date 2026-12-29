# Technology comparison (V2, Proposed)

Ratings are engineering judgement, not benchmarks, unless a source is in research/notes.md.

| Component | Choice | Main alternative | Why the choice | What we give up |
| --- | --- | --- | --- | --- |
| Language / API | Python, FastAPI, SSE | Node/TypeScript | Parsing and ML libraries in one language | Second language for the widget |
| Store | PostgreSQL 17+ with pgvector 0.8+ | Qdrant; LanceDB; SQLite | One backup, one permission model, RLS | Less specialised search |
| Vector index | Exact scan per tenant | HNSW | No recall loss or tuning at 5,000 chunks | Cost grows linearly with tenant size |
| Keyword | Postgres full-text, ranked `ts_rank_cd` | BM25 extension; OpenSearch | Built in | No corpus-wide term weighting |
| Jobs | Postgres `SKIP LOCKED` | Redis queue | No new service | Lower throughput ceiling |
| Embedding runtime | FastEmbed (ONNX) | sentence-transformers; hosted API | Small image, CPU, no per-call fee | Limited model list |
| Embedding model | bge-small-en-v1.5 (384d) | arctic-embed-s; hosted | Small, mature, built into FastEmbed | English only |
| Reranker | None at first | ms-marco-MiniLM-L-6 (about 80 MB, in FastEmbed) | Latency and one less moving part | Some ranking quality |
| LLM | Groq gpt-oss-20b, `reasoning_effort=low`, reasoning excluded | gpt-oss-120b; another hosted provider; self-hosted | Low price, open weights | Provider churn; data leaves our server |
| Crawl/extract | HTTP client + trafilatura + extruct | Playwright; Crawl4AI | Cheap and predictable | Weak on JavaScript-only pages |
| Files | pypdf, python-docx | Docling; OCR | Light | No scanned PDFs, weaker tables |
| Orchestration | Plain code | LangChain, LlamaIndex | Pipeline is short and must be auditable | We write the glue |
| Widget | TypeScript, Shadow DOM | iframe; Preact | Size target | See 08: an iframe isolates better |
| Hosting | One VM, Compose | PaaS; Kubernetes | Cost, simplicity | Single point of failure |

## Cost and maturity notes
- Every chosen component except inference is open source; cost is server time and our time.
- **Multilingual:** `multilingual-e5-small` is *not* in FastEmbed's built-in list (checked, 0.10.0). It needs custom-model registration and `query:`/`passage:` prefixes. `paraphrase-multilingual-MiniLM-L12-v2` is built in. Compare both on real questions before choosing.
- **Provider failover:** the adapter must support a second OpenAI-compatible provider, switched by config. Choose and test it in Phase 2.
- **Widget vs iframe:** decide in Phase 4. Shadow DOM is smaller; an iframe keeps the host page's scripts away from the chat. Prototype both and measure size.

## Fit with lightweight, low-cost, multi-tenant goals
| Choice | Fit | Open point |
| --- | --- | --- |
| Postgres monolith, RLS | Good: one service to run and back up | RLS is not an injection boundary |
| Local bge-small | Good: no per-call fee | API memory use unmeasured |
| Exact search | Good at assumed scale | Linear in tenant size |
| Hosted gpt-oss | Low per-question cost, not free | Prices differ from V2; throughput caps; validate provider in Phase 0 |
| Single VM | Cheapest | No redundancy |
| Shadow DOM widget | Small | Size unmeasured |

Pin pgvector 0.8.7 or later. Our database measurements used 0.8.1 on a throwaway server.
