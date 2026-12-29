# RAG workflows (V2, Proposed)

## 1. Request pipeline
1. Authenticate; take tenant from the credential.
2. Check limits, spend cap, pause switch.
3. **Route by rules:** greeting/thanks (canned reply, no model) → contact/handoff request (tenant's contact text) → product question (section 5) → knowledge question.
4. Build the standalone query. If the message has pronouns or is very short, prepend the previous user turn and the last cited product or page title. Add a model rewrite only if the follow-up tests fail.
5. Cache lookup, **only for turns with no conversation dependency**.
6. Embed once. Vector top 30 and keyword top 30, both filtered by tenant. Keyword terms are OR-ed (`websearch_to_tsquery` alone requires all terms).
7. Fuse with reciprocal rank fusion.
8. Gate, build context, generate, check, stream.

## 2. Gate
RRF scores order results and never decide scope. Pass if top cosine ≥ `T_high`, or top cosine ≥ `T_low` and a distinctive query term matches. No values are set yet: calibrate per embedding model on the labelled set, store with the model version, and favour passing borderline cases to the model, which can still answer `[NOT_FOUND]`.

## 3. Context
- Up to 6 passages, about 2,000 tokens; drop near-identical text; at most 3 per document.
- Each passage has an ID, title, heading path and updated date, delimited as untrusted data.
- Last 2 turns of history, marked as conversation, never as evidence.

## 4. Response protocol
The model's first output is one tag.

| Tag | Strict | Hybrid |
| --- | --- | --- |
| `[OK:1,3]` | Check and stream | Same |
| `[PARTIAL:2]` | Supported part plus "the site does not say…", or refuse (tenant setting) | Escalate |
| `[NOT_FOUND]` | Fallback | Escalate |
| Missing or malformed | Fallback | Fallback |

The tag is the model's own judgement. Its accuracy, especially for `PARTIAL`, is measured, not assumed.

**Release rule:** buffer to a sentence end, check, then send. **Grounding check** (no model call):
- Normalise numbers (currency symbols, separators, units) and dates before comparing.
- Numbers, dates, URLs, emails and phones must appear in a cited passage or a code result.
- Catalogue product names in the answer must be in the cited passages or result.
- List numbering is ignored. Identifiers the visitor typed (such as a postcode or model number) may be repeated; amounts, percentages and durations may not.
- On failure, stop; send a caveat, or the fallback if nothing was sent.

It does **not** catch a real value attached to the wrong item, wrong non-numeric claims, invented non-catalogue names, or omissions. Citations are returned as source links built by the server from passage IDs; model-written links are removed.

## 5. Product questions
Rules detect filter/sort/compare/price intents and extract constraints against known categories, brands and price fields. Code runs a parameterised query and formats a table or list; the model writes the framing sentence only. If constraints cannot be parsed, fall back to retrieval and say so; never let the model compute. Show "price as of <last sync>".

## 6. Mode policy
### Source priority
1. Tenant structured product data  2. Tenant documents  3. Universal KB  4. Model general knowledge.

### Conflicts
Within a tenant: structured data beats page text; otherwise newer beats older; if unresolved, state both with sources and log it for the client. Tenant beats universal and model, without mentioning the conflict to the visitor.

### What the model may do
| Activity | Strict | Hybrid |
| --- | --- | --- |
| Summarise, compare, combine cited tenant facts | Yes | Yes |
| Arithmetic | Code only | Code only |
| Explain general concepts from universal KB | No | Yes, labelled |
| Explain from model knowledge | No | **Yes, labelled "General information"** (changed from V1; needs approval) |
| State this client's prices, stock, policies, contacts, promises | From tenant only | From tenant only |
| Medical, legal or financial advice beyond what tenant content says | No | No; point to a professional |

Tenant setting `general_knowledge: on | off` (proposed default on for Hybrid). This lets Hybrid work before a universal KB exists.

### Escalation (Hybrid)
`PARTIAL`, `NOT_FOUND` or a failed gate → search universal KB with the same vector → generate once more with tenant and universal passages. No text has been shown yet, so nothing is retracted. At most two model calls per question.

**Client-specific questions never use model knowledge.** If rules detect price, stock, delivery, returns, policy or contact intent, or a question addressed to the business ("do you…"), only tenant content may answer; otherwise the fallback. The rules will miss some, so the prompt repeats the restriction and the Hybrid set tests it.

**Second call:** input is tenant passages, universal passages if any, and whether general knowledge is allowed. Output starts with `[ANSWER]` or `[NOT_FOUND]`; each following paragraph starts with `[SITE:ids]` or `[GENERAL]`. An unmarked paragraph is dropped. If neither universal passages nor general knowledge is available, there is no second call.

**First Hybrid release:** general knowledge only. Universal KB retrieval and versioning stay in the design and are built once an owner exists.

Output is in separate segments: **From this site** (tag `site`), **General information** (tag `general`). The grounding check applies in full to site segments. General segments may contain numbers but no currency amounts, contacts or URLs unless a universal passage supplies them. Code cannot reliably detect a client-specific claim worded as general knowledge; this is a residual risk, tested in the Hybrid set.

### Unsupported answers
Fallback text, the client's contact route if configured, and an entry in the unanswered list.

## 7. Caching
Key: tenant, mode and config version, tenant KB version, universal KB version, prompt version, model, embedding version, normalised standalone query. Store only checked `OK` answers. Expire in 24 h. No semantic cache.
