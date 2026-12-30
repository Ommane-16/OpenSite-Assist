# Architecture approval review, 28 December 2026

**Verdict: Phase 1 can begin once the owner approves ADR 001, 002, 010, 014 and 015.** Nothing is marked Accepted until then. The architecture as a whole is not yet approved: the LLM provider is unvalidated.

## Ready for approval
| Decision | ADR |
| --- | --- |
| Modular monolith on Postgres with RLS; one pipeline, two mode policies | 001, 002 |
| Gate on similarity; no reranker or semantic cache; standalone-only cache | 005, 007, 012 |
| Tenant scan for keywords; composite keys; SQL migrations; operator and backup roles | 009, 010, 014, 015 |

With conditions: English-only embeddings (003); product queries only for a shop pilot (006); labelled general knowledge in Hybrid (008); exact vector search, retested on real data (011).

## Needs investigation
| Item | How | By |
| --- | --- | --- |
| LLM provider: price, limits, data terms, quality (004) | Account check; bake-off with a second provider | Phase 0, before 2 |
| Sentence checking against latency target (013) | Spike | Phase 0 |
| Embedding model and gate thresholds | Labelled set | Phases 0-2 |
| `PARTIAL` tag reliability | Evaluation | Phase 2 |
| Widget size; Shadow DOM or iframe | Prototype | Phase 4 |

## Changes made
1. Corrected Groq prices (about $2.3-2.7 per 1,000 Strict conversations, not $1.2-1.6) and limits (free: 100 requests/day).
2. Lowered assumed peak from 10 to 1 question/s: published Developer limits allow about 1.4/s.
3. Added operator and backup roles; minimum pgvector 0.8.7; stated that RLS does not stop SQL injection; redaction applies to visitor text only.
4. Made product queries conditional on a shop pilot; comparison view deferred. The table and routing seam stay.
5. Finalised Hybrid: client-specific questions never use model knowledge; defined the second-call format; universal KB built once it has an owner.
6. Filled API gaps (bot selection, key scopes, source body, error event, health) and crawl rules.
7. Labelled requirement types and recorded the free-versus-paid conflict.

## Questions for the owner
| Question | Recommendation | Blocks |
| --- | --- | --- |
| Approve the five Phase 1 decisions? | Yes | Phase 1 |
| Paid inference acceptable? | Yes | Phase 2 |
| Is the pilot client a shop? Who is it? | Confirm | 1b |
| English only? | Yes | 1b |
| General knowledge on by default in Hybrid? | Yes | 6 |
| Universal KB owner and scope | Defer KB | KB only |
| Team size and dates | - | Any date commitment |

## Remaining risks
Provider price and limit changes; prompt injection; wrong or stale prices; model misreporting partial coverage; client-specific claims worded as general knowledge; single server; SQL injection bypassing RLS.

## Limits of this review
Database behaviour was tested on Postgres 16.16 with pgvector 0.8.1 and synthetic data, not the proposed 17 and 0.8.7. Provider figures come from documentation, not our account. No model quality, latency or widget size has been measured. The reviewer also wrote V2, so a second human reviewer is advisable, especially for section 08.

## Approvals recorded after this review
30 December 2026: the project owner accepted ADR-001, 002, 010, 014 and 015.

Implementation deferral, not a change to ADR-015: the backup role and its credentials are created in Phase 5, with backups. No `BYPASSRLS` login exists before then.
