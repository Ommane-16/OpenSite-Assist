# Decision log

| ID | Decision | Why | Status | Revisit when |
| --- | --- | --- | --- | --- |
| D1 | Modular monolith, one Postgres | Least to operate; row-level security | Proposed | Vector search is a measured bottleneck |
| D2 | One pipeline, two policies | No duplicate code | Proposed | - |
| D3 | Local small embeddings | Size and cost | Proposed | Languages or quality require change |
| D4 | Hosted open-weight LLM behind adapter | Latency; models get retired | Proposed | Price, privacy or retirement |
| D5 | Gate on similarity, not RRF | RRF reflects rank only | Proposed | - |
| D6 | Product query path from Phase 1 | Assumed shop client | Proposed | First client is not a shop |
| D7 | No reranker or semantic cache at first | Complexity, wrong-answer risk | Proposed | Tests show need |
