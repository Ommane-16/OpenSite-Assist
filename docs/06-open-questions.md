# Open questions and risks

## Decide in Phase 0
- [ ] Is the first client a shop (A1)? Public content only, anonymous visitors (A5, A6)?
- [ ] Languages at launch (A2)?
- [ ] Approve model general knowledge in Hybrid, on by default (ADR-008)?
- [ ] Paid inference budget, data region, provider terms (A4)?
- [ ] Will there be a universal KB at all? If so: owner, scope, review cadence, licence of content.
- [ ] Is daily price refresh acceptable to the client?
- [ ] Expected clients and monthly questions (A3)?
- [ ] Team size, skills, target date?
- [ ] Which privacy laws apply?

## Unresolved technical points
Gate thresholds; embedding model; Shadow DOM or iframe; second LLM provider; whether tags are reliable enough for `PARTIAL`.

## Risks
| Risk | Likelihood | Impact | Response |
| --- | --- | --- | --- |
| Sentence check or reasoning time breaks latency target | Medium | Medium | Phase 0 spike |
| Model misreports `PARTIAL` | High | Medium | Measure; caveat default |
| Provider retires a model or changes limits | High | Medium | Adapter, second provider, regression set |
| Poor or JavaScript-only client content | Medium | High | Ingestion report; browser opt-in |
| Wrong price shown (stale or misattributed) | Medium | High | Code-formatted prices, sync date, connectors later |
| Cross-tenant leak | Low | Severe | Controls in 08, blocking tests |
| Single server outage | Medium | Medium | Backups, restore drill, honest availability |
| Key abuse drives cost | Medium | Medium | Limits, caps, pause |
