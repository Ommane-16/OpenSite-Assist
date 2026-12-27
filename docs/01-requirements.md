# Requirements (V2, Proposed)

## Confirmed (stated by the project owner)
| ID | Requirement |
| --- | --- |
| C1 | Multi-tenant chatbot, embeddable by script tag or API |
| C2 | Per-client modes: Strict Site, and Hybrid / Universal (client KB plus universal KB **or** general model reasoning) |
| C3 | Small widget, compact index, low compute, fast responses; extra cost allowed only on the universal path |
| C4 | Simple ingestion, configuration and guardrails |
| C5 | PostgreSQL + pgvector monolith with row-level security (RLS) |
| C6 | Widget under 5 KB loader / 25 KB chat UI, gzipped; model first token under 1.5 s |
| C7 | Refusal tags, partial-match escalation, versioned universal KB, delta sync, PII redaction, CSP, CI evaluation gates |

## Assumed (confirm before Phase 0 ends)
| ID | Assumption | If wrong |
| --- | --- | --- |
| A1 | First client is one online shop | Product path moves later |
| A2 | English only at launch | Different embedding model and test set |
| A3 | Up to 100 tenants, 5,000 chunks each, peak 10 questions/s | Resize; consider HNSW or a second server |
| A4 | Paid LLM inference is acceptable | Conflicts with the first "free stack" proposal; a free tier cannot carry clients |
| A5 | Visitors are anonymous; no order or account lookups | Needs end-user authentication and tools |
| A6 | Public content only, no per-user document permissions | Needs a permission model in retrieval |

## Users and use cases
- **Visitor:** asks about products, policies and services; gets a cited answer or a clear "not found".
- **Client admin:** verifies a domain, adds sources, sets mode and fallback, previews, reads unanswered questions.
- **Operator (us):** onboards, monitors, pauses a tenant, deletes data, maintains universal content.

Not targeted: internal document search with per-user permissions, transactional agents, regulated advice.

## Functional requirements
| ID | Requirement | Acceptance |
| --- | --- | --- |
| F1 | Ingest sitemap/URL, PDF, DOCX, Markdown, text | Per-item status visible; failures do not replace good content |
| F2 | Re-sync changes and deletions | Changed page searchable after the next run; deleted page gone |
| F3 | Answer in Strict or Hybrid mode with sources | See 12-testing.md |
| F4 | Filter, sort, compare products | Numbers match the products table |
| F5 | Follow-up questions within a session | Follow-up test set passes |
| F6 | Configure mode, fallback, partial behaviour, theme | Takes effect without redeploy |
| F7 | Feedback, unanswered list, usage per tenant | Visible to operator |
| F8 | Delete a document, source or tenant | Gone from search and cache at once; from backups within retention |

## Non-functional requirements (targets, unmeasured unless noted)
| Area | Target |
| --- | --- |
| Isolation | Zero cross-tenant reads in tests (release blocker) |
| Latency, p95 | See 11-performance-and-cost.md |
| Availability | 99.5% monthly for the pilot (single server; no higher promise) |
| Recovery | Lose at most 24 h of data; restore within 4 h; drill before pilot |
| Accessibility | Keyboard and screen-reader usable widget; WCAG 2.2 AA intended |
| Retention | Messages 30 days by default, configurable downwards |

## Non-goals
Promising zero hallucination, price monitoring, review mining, multi-site aggregation, model tools.

## Legal
If the service processes personal data of people in India, most operative duties under the DPDP Rules 2025 are scheduled from 13 May 2027. Other laws (for example GDPR) may apply by audience. Get legal advice on notice, retention, processors and children's data before the pilot.
