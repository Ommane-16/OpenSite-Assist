# Research notes (checked late December 2026; recheck before relying)

| Finding | Source |
| --- | --- |
| Groq retired Llama 3.3 70B and 3.1 8B on free/developer tiers (16 Aug 2026) | https://console.groq.com/docs/deprecations |
| gpt-oss-20b $0.075/$0.30, gpt-oss-120b $0.15/$0.60 per million input/output tokens | https://console.groq.com/docs/models.md |
| Free tier about 30 req/min, 1,000/day, 8K tokens/min, 200K/day (third-party) | https://raw.githubusercontent.com/RitOnchain/awesome-free-ai-apis/master/providers/groq.md |
| Crawl4AI Docker API had serious advisories in 2026; use as isolated library | https://advisories.gitlab.com/pypi/crawl4ai/GHSA-365w-hqf6-vxfg/ |

## Estimates (our arithmetic, not measurements)
- At 2,500 input + 400 output tokens: about $0.31 per 1,000 questions on gpt-oss-20b.
- Free token limits allow about 69 such questions a day across all tenants.
- 500k chunks: about 0.4 GB of vectors; plan 2-5 GB in total.
