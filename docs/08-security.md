# Security architecture (V2, Proposed)

## Tenant isolation in the database
- Roles: `migrator` (owns tables), `app` and `worker` (not owner, not superuser, no `BYPASSRLS`). RLS is forced.
- Each transaction runs `set_config('app.tenant', $1, true)` (`SET LOCAL` cannot take a parameter). Policies compare with `nullif(current_setting('app.tenant', true), '')::uuid`: after a transaction the setting reads as an empty string, and a plain cast then raises an error.
- **Composite foreign keys** `(tenant_id, parent_id)` on every child table. Foreign-key checks bypass RLS; we reproduced a tenant inserting a row that pointed at another tenant's document.
- Lookups that happen before the tenant is known (API key) and job claiming use two narrow `SECURITY DEFINER` functions with a fixed `search_path`. They are owned by a `NOLOGIN` role with its own read policy, not by the table owner: under forced RLS an owner-run function sees no rows.
- **Operator role:** forced RLS also binds the table owner, so the CLI uses a separate `operator` role with its own explicit policies (measured: the owner listed no tenants).
- **Backup role:** dumps run as a role with `BYPASSRLS`, used for nothing else (measured: an owner dump with `row_security=off` errors).
- Data migrations must set tenant context or use a role that bypasses RLS; otherwise they silently touch no rows.
- Require **pgvector 0.8.7 or later** (fixes CVE-2026-103484).
- Universal tables have no tenant column; `app` may only read them.
- **Full-text and RLS:** `@@` is not leakproof, so under RLS Postgres does not use the GIN index. We filter tenant rows by B-tree and scan them. Do not mark the function leakproof. Revisit if tenants grow large.

## Credentials
| Credential | Use | Controls |
| --- | --- | --- |
| Public bot key | Starts a session | Identifies only; assume it is copied |
| Session token | Chat, feedback | Signed, 15 min, bound to tenant, bot, origin and session ID |
| Secret key | Server API, admin | Stored hashed, prefixed, rotatable, never in a browser |

CORS and `Origin` checks stop other websites' browser code, not scripts. They are not authentication. No cookies are used.

## Threats
| Attack | Control | Test |
| --- | --- | --- |
| Scripted use of a copied key to run up cost | Per-IP, session and tenant limits; daily spend cap; pause; bot challenge if abused | Load beyond limits |
| Reading another tenant through a bug | RLS, composite keys, tenant from credential | Cross-tenant suite |
| Guessing another visitor's history | History keyed to the signed session only | Forged and expired tokens |
| Cached answer crossing tenants or versions | Tenant and versions in key | Same question, two tenants |
| Job acting on the wrong tenant | Tenant set from the job row in every job transaction | Mixed-tenant queue test |
| Injection hidden in a page or upload | Delimit; strip our tags; no tools or secrets; server-built links | Suite in 12 |
| Injected link or image leaking data | No images; remove model links; allow only source URLs | Suite in 12 |
| SSRF via crawl URL, redirect or DNS rebinding | http/https only; resolve, block private/link-local/metadata ranges (IPv4 and IPv6), connect to the checked IP, recheck each redirect; egress firewall | SSRF suite |
| Crawling a site the client does not own | DNS or file verification | Unverified domain rejected |
| Malicious upload (zip bomb, parser bug) | Type sniffing, size and expansion limits, sandboxed subprocess, no network | Hostile file set |
| Cross-site scripting through answers | Render text or a small safe Markdown subset | Payload tests |
| Stolen backup or server | Encrypted backups, patched host, secrets outside the repo | Restore drill |
| Vulnerable dependency | Pinned lockfiles, scanning in CI; never expose Crawl4AI's Docker API | CI |

## Personal data
- On **visitor text only** (client contact details must survive), redact emails, phone and card numbers before storage, logs **and the model call**, unless the tenant's flow needs them. Patterns miss names and addresses.
- Messages kept 30 days; usage counters hold no message text.
- Model provider: Groq states it does not retain inference data by default and offers Zero Data Retention. Enable it, and record the provider as a processor.
- Deletion: cascade by tenant, purge cache, expire backups within 35 days, keep a content-free deletion record.

## Residual risks
RLS with a session setting guards against application mistakes, not against SQL injection: code running arbitrary SQL as `app` could set another tenant. Parameterised queries only, with a CI check against string-built SQL.

Prompt injection cannot be fully prevented. A successful one can still produce wrong text for that tenant's visitors. A copied public key can spend up to the daily cap.
