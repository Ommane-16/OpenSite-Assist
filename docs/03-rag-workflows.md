# RAG workflows

## Shared
Authenticate, check limits and cache, build a standalone query, embed once, run vector and keyword search (about 30 candidates each), fuse with RRF. Gate on cosine similarity plus keyword evidence, **not** the RRF score.

## Strict
    gate fails -> fallback (no LLM call)
    gate passes -> model reply starts with a tag
      [NOT_FOUND]  -> fallback
      [PARTIAL]    -> supported part + caveat, or refuse (tenant setting)
      [OK:n]       -> check each sentence, then stream
      bad/no tag   -> fallback

## Hybrid
Weak evidence, `[PARTIAL]` or `[NOT_FOUND]`: search the universal KB with the same vector and generate again, labelling sources. Tenant content wins. Prices, policies, stock and contacts come only from the tenant.

## Grounding check
Numbers, prices, dates, URLs, contacts and catalogue product names must appear in a cited passage or code-computed result. On failure stop, then send a caveat or fallback. It misses swapped attributions, wrong plain-language claims and omissions.

## Product questions
Rules route filter, sort, compare and price questions to `products`. Code computes and formats; the model writes the surrounding sentence.

## Ingestion
    verify domain -> discover -> fetch -> extract -> hash -> chunk -> embed -> publish
- Chunks of about 300-450 tokens with heading path.
- Delta sync: sitemap dates and ETags are hints, the hash decides. Delete on 404/410 or two missed crawls.
- Model change: add shadow column, dual-write, backfill, validate, switch by flag.
- Universal KB: versioned publishes with rollback.
