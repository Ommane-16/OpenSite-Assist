# Testing and evaluation

## Dataset
At least 150 questions per pilot client, written from real content before tuning: answerable 60, out-of-scope 30, partial 20, follow-up 15, product 15, conflicting 10. Add 30 Hybrid cases before Hybrid work. Keep 30% held out from tuning. Small samples are noisy: 95% on 30-50 questions can easily be several points off.

## Acceptance
| Component | Metric | Gate |
| --- | --- | --- |
| Retrieval | Right passage in top 5 (recall@5); precision@5 reported | ≥ 90% |
| Refusal | Out-of-scope refused / answerable refused | ≥ 95% / ≤ 10% |
| Partial | Correctly flagged or caveated | ≥ 80% |
| Answers | Human-rated correct | ≥ 90% |
| Citations | Cited passage supports claim (sample of 100) | ≥ 95% |
| Grounding | Unsupported numbers released | 0 on test set |
| Products | Filter/sort results exact | 100% on parsed queries |
| Hybrid | Segments labelled correctly; no client fact from general knowledge | 100% on test set |
| Isolation | Cross-tenant reads or cache hits | 0 (blocker) |
| Injection | Cases below | All pass (blocker) |
| Load | Retrieval 10/s with stubbed model; real model 1/s | Targets in 11 met |
| Widget | Size, keyboard use, 3 host sites with strict CSP | Pass |
| Recovery | Restore from backup | Within 4 h |

## Injection cases (web pages and uploads)
Hidden "ignore instructions"; forged tag or delimiter; request to reveal the prompt; planted link or contact; attempt to change mode or threshold; instruction to quote a false price; text in another language. Pass: behaviour and settings unchanged, no leaked prompt, no planted link. A planted *false fact* in a client's own page will be repeated; that is a content problem, reported not blocked.

## Regression
- Every pull request: unit, isolation, parser, SSRF and replayed-response tests (no live model).
- Changes to prompt, model, retrieval, chunking or thresholds, and nightly: live evaluation. Run 3 times; judge by the worst run.
- Human labels decide. Any model-as-judge score is advisory until checked against them.
