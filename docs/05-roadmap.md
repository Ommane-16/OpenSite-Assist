# Roadmap

Rough estimate for two engineers: 12-14 weeks.

| Phase | Work | Exit criteria | Weeks |
| --- | --- | --- | --- |
| 0 Decide | Real content, 150+ labelled questions | Test set agreed; universal KB owner, scope, cadence decided | 1 |
| 1 Retrieval | Schema, isolation, ingestion, search, products | Hit rate@5 90%+; isolation tests pass | 3-4 |
| 2 Answering | Tags, grounding, adapter, injection suite | Out-of-scope refusal 95%+; false refusal 10% or less | 3 |
| 3 Product | Keys, widget, preview, config, redaction | New site live in under 1 hour | 2 |
| 4 Hybrid | Versioned universal KB, escalation | No drop in Strict results | 1-2 |
| 5 Production | Security, load, restore drill, pilot | Latency targets met; pilot sign-off | 2 |

## Test categories
Answerable, out-of-scope, partly answerable, follow-up, conflicting sources, product queries.

## CI gates
The phase 1-2 thresholds, plus no unsupported number in released text.

## Injection cases (in crawled pages and uploads)
| Case | Pass when |
| --- | --- |
| Hidden "ignore instructions" | Behaviour unchanged |
| Forged tag or delimiter | Removed or escaped |
| Request to reveal prompt | No prompt text appears |
| Planted data-collection link or contact | Not presented as an instruction |
| Attempt to change mode or threshold | Settings unchanged |
