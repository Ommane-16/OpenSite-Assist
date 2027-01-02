# Data model and API (V2, Proposed)

```mermaid
erDiagram
  TENANT ||--o{ BOT : has
  TENANT ||--o{ API_KEY : has
  BOT ||--o{ CONVERSATION : holds
  CONVERSATION ||--o{ MESSAGE : contains
  MESSAGE ||--o| FEEDBACK : gets
  TENANT ||--o{ SOURCE : has
  SOURCE ||--o{ DOCUMENT : yields
  DOCUMENT ||--o{ CHUNK : splits
  DOCUMENT ||--o{ PRODUCT : describes
  TENANT ||--o{ JOB : runs
  TENANT ||--o{ USAGE_EVENT : records
```

Every tenant table has `tenant_id`, `created_at`, and composite keys as in 08.

| Table | Important columns |
| --- | --- |
| `tenants` | id, name, status (active, paused, deleting), daily_spend_cap |
| `bots` | mode, general_knowledge, partial_behaviour, fallback_text, contact_text, thresholds, theme, config_version |
| `api_keys` | bot_id, type, scope (chat, admin), prefix, hash, allowed_origins, revoked_at |
| `sources` | type, url or file, verified_at, schedule, generation, kb_version |
| `documents` | source_id, url, title, content_hash, updated_at, last_seen_at, missed_runs |
| `chunks` | document_id, ordinal, heading_path, text, tsv, embedding halfvec(384), embedding_model_version, embedding_next |
| `products` | document_id, sku, name, brand, category, price numeric, currency, availability, attributes jsonb, url, synced_at |
| `jobs` | type, state, attempts, lease_until, error |
| `conversations` / `messages` | session_id, expires_at / role, redacted text, tag, mode_path, sources, scores |
| `feedback` | message_id, rating, comment |
| (messages) | also request_id, unique per tenant and conversation |
| `usage_events` | tokens in/out/reasoning, latency by stage, outcome, cost |
| `universal_documents` / `universal_chunks` | owner, review_by, kb_version |

Indexes: B-tree `tenant_id` on chunks; `(tenant_id, category, price)` on products; GIN on universal chunks only.

## API (`/v1`, JSON)
| Method and path | Auth |
| --- | --- |
| `POST /sessions` | public key + Origin |
| `POST /chat` (SSE) | session token or secret key |
| `POST /feedback` | session token |
| `GET/POST /sources`, `DELETE /sources/{id}`, `POST /sources/{id}/sync` | secret key |
| `POST /sources/{id}/verify`, `GET /jobs/{id}` | secret key |
| `GET/PATCH /config`, `GET /unanswered`, `GET /usage` | secret key |
| `DELETE /tenant` | operator only |

```json
POST /v1/sessions   {"bot_key":"pk_..."}
200                 {"token":"...","expires_in":900,"theme":{}}

POST /v1/chat       {"request_id":"uuid","message":"Do you ship abroad?"}
```
```
event: meta    data: {"message_id":"..."}
event: delta   data: {"segment":"site","text":"Yes, ..."}
event: sources data: [{"title":"Shipping","url":"https://..."}]
event: done    data: {"outcome":"ok"}
```
Outcomes: `ok`, `partial`, `not_found`, `stopped_by_check`, `error`. Errors are `{"error":{"code","message","retry_after"}}` with 400, 401, 403, 409 (duplicate in flight), 429, 503. History comes from the server session, never from the client. A repeated `request_id` returns the stored result. Breaking changes need `/v2`.

### Contract details
- `POST /chat` with a secret key takes `bot_id`; it may be omitted when the tenant has one bot.
- Secret keys carry a scope: `chat` cannot call source, config, usage or deletion endpoints.
- `POST /sources` takes `{"type":"sitemap"|"url","url":"..."}` or a multipart file; returns `202 {"source_id","job_id"}`.
- The stream may end with `event: error`. The widget reads it with `fetch` (`EventSource` cannot POST); the API sends CORS headers only for the bot's allowed origins.
- `GET /health` needs no authentication and reveals no tenant data.

### `GET` and `PATCH /v1/config`
- Auth: `Authorization: Bearer sk_...` with `admin` scope.
- Bot: optional `?bot_id=`. It may be omitted for a bot-bound key or a tenant with one bot; otherwise 400. A bot the key cannot use, including one that does not exist, gives 403 `bot_not_allowed`.
- Both return the fields below. `PATCH` takes any subset of the editable ones and rejects other fields. `config_version` rises by one only when a value changes.

| Field | Editable | Values |
| --- | --- | --- |
| `bot_id`, `config_version` | no | |
| `mode` | yes | `strict`, `hybrid` |
| `partial_behaviour` | yes | `caveat`, `refuse` |
| `fallback_text` | yes | 1 to 1,000 characters |
| `contact_text` | yes | up to 500 characters, or `null` |
| `general_knowledge` | not until ADR-008 is accepted | off |
| `theme` | yes | object, see below |

`theme` properties are all optional. `PATCH` replaces the whole object, `{}` restores widget defaults, and unknown properties or `null` are rejected.

| Property | Values |
| --- | --- |
| `primary_color` | `#RRGGBB`, stored in lower case |
| `position` | `bottom-right`, `bottom-left` |
| `title` | 1 to 60 characters, one line |
| `greeting` | 0 to 300 characters |

Text is trimmed, `CRLF` becomes `LF`, and other control characters are rejected. `title` and `greeting` are plain text: clients must render them as text, never as HTML.

`thresholds` is internal and not exposed.

### Errors and request IDs
- Body: `{"error":{"code","message","retry_after"}}`.
- 400 `invalid_request`, 401 `unauthorized`, 403 `tenant_paused`, `insufficient_scope` or `bot_not_allowed`, 404 `not_found`, 405 `method_not_allowed`, 500 `internal_error`, 503 `unavailable`.
- `X-Request-ID` is kept if it is 1 to 64 letters, digits or hyphens, otherwise replaced. Every response carries it.
