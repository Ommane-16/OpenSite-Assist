# Ingestion and indexing (V2, Proposed)

```mermaid
flowchart LR
  V[Verify domain] --> D[Discover] --> F[Fetch] --> X[Extract] --> H{Hash changed?}
  H -- no --> K[Mark seen]
  H -- yes --> C[Chunk] --> E[Embed] --> U[Replace document in one transaction]
  U --> B[Bump KB version]
```

## Discovery and fetch
- Sitemaps from `robots.txt`, then `/sitemap.xml`, including index files. Without one, same-host link crawl with depth and page caps.
- Normalise URLs: canonical link, strip tracking parameters and fragments.
- Respect robots.txt; identify our user agent; limit to 2 requests/s per site; honour `Retry-After`. No stealth.
- JavaScript pages: flag when extracted text is very thin. Operator enables browser rendering per source (Playwright, isolated, same egress filter).

## Parsing
- HTML: trafilatura for main text; extruct for JSON-LD products and offers. Keep tables with their headers.
- PDF without a text layer: report "needs OCR" and skip. OCR is deferred.
- Parse uploads in a subprocess with memory and time limits.

## Chunking
- Split on headings, then paragraphs: 250-400 tokens, about 50 overlap, counted with the embedding model's tokenizer.
- Heading path and any model prefix count towards the 512-token limit.
- One product becomes one row in `products` and one searchable chunk.

## Updates and failures
- Sitemap dates and ETags are hints; the text hash decides.
- Delete on 404/410, or after two successful crawls without the item.
- **Mass-deletion guard:** if a run would remove more than 30% of a source's documents, hold for review.
- Job states: queued, running, succeeded, partial, failed, held. Retry transient errors 3 times with backoff; jobs have leases so a crashed worker's job is reclaimed. Every step is safe to repeat.
- Record status and reason per URL. A failed fetch keeps the previous version.
- Exact duplicates are stored once per tenant; near-duplicate detection is deferred.

## Re-indexing
- **Chunking change:** build a new `generation` per source; switch when complete and evaluated.
- **Embedding change:** add `embedding_next`, dual-write, backfill, evaluate, switch by flag, drop the old column later.
- **Universal KB:** publish numbered versions; rollback repoints. Needs a named owner before any universal content is loaded.

## Fetch rules
- `robots.txt` unreachable with a server error: do not crawl (RFC 9309). A page newly disallowed is removed.
- Reject redirects that leave verified hosts. Each subdomain is verified separately; recheck verification periodically.
- Verification by DNS record, file, or meta tag (hosted shops often cannot add files).
- Cap response size, decompressed size and time.
