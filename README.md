# RAG Chatbot Platform

Multi-tenant, embeddable chatbot with two modes: **Strict Site** (tenant content only) and **Hybrid / Universal** (tenant content plus a shared knowledge base).

**Status: planning. No application code yet.**

| Document | Contents |
| --- | --- |
| [Requirements](docs/01-requirements.md) | Goals, constraints, targets |
| [Architecture](docs/02-architecture.md) | Stack, data, APIs, security |
| [RAG workflows](docs/03-rag-workflows.md) | Retrieval, gating, streaming, ingestion |
| [Features](docs/04-features.md) | Must-have and later |
| [Roadmap](docs/05-roadmap.md) | Phases, exit criteria, tests |
| [Open questions](docs/06-open-questions.md) | What to settle next |
| [Decisions](docs/decisions/README.md) | Decision log |
| [Research](docs/research/notes.md) | Findings and sources |
| [Ideas](docs/ideas/backlog.md) | Unvetted ideas |

## How we work
- These files are the source of truth from now on; the earlier blueprint document is a snapshot.
- Change plans on a branch and review before merging.
- A decision is **Proposed** until the team marks it **Accepted**.
- Never commit secrets or client data.
