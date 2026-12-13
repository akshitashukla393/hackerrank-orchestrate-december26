# Usage report

- Run id: `20261212T193954Z`; requests file: `dataset/marketing_requests.csv`; rows written: 500/500; errors: 0
- Provider: `gemini`; model: `gemini-3.1-flash-lite`; prompt version: `d6a2f91851b1`; git commit: `7c9f3a8b58fd`; dataset fingerprint: `ce07a038deb0a43e over 43 files`
- Config: `{"allow_api": true, "cache_dir": "code/.cache/llm", "llm_scope": "all", "max_calls": 85, "provider": "gemini", "workers": 2}`

## Actual model usage (from provider usage metadata)

| model | fresh calls | cached calls | failed calls | input tok | output tok | thinking tok | images | paid-equivalent USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| gemini-3.1-flash-lite | 76 | 413 | 1 | 150,134 | 13,562 | 17,364 | 463 | 0.0839 |

Total paid-equivalent cost of fresh calls: **$0.0839** ($0.00110 per successful call). Cached calls reuse an earlier response and cost nothing; their original token counts are shown separately below. Free-tier calls are billed $0; the paid-equivalent figure is what the same tokens would cost on the paid tier.

Cached responses reused: 413 (original tokens: input 980,630, output+thinking 273,305).

Failed or skipped calls by kind: server=1

Per-case LLM status: cached=412, fallback:server=1, not_needed=11, ok=76

## Full submitted run across three invocations

The submitted `output.csv` was produced by one command, run three times. The response cache let each invocation reuse every earlier answer, so later invocations only sent the cases still on fallback. The table above covers the last invocation; this section totals all three. Per-call records come from each invocation's `llm_calls.jsonl`.

| invocation | requests sent to Gemini | ok | server errors | quota refusals sent | not sent (local limit / quota breaker) | reused from cache |
|---|---:|---:|---:|---:|---:|---:|
| 1. full run, stopped at the local daily limit of 450 | 381 | 379 | 2 | 0 | 109 | 0 |
| 2. same-day resume, stopped by Google quota (429) | 35 | 34 | 0 | 1 | 76 | 379 |
| 3. resume with a key from a second Google project | 77 | 76 | 1 | 0 | 0 | 413 |
| **total** | **493** | **489** | **3** | **1** | | |

- Tokens over all fresh calls: input **1,130,764**, output **109,870**, thinking **194,361** (images: 463 across 106 cases).
- Paid-equivalent cost: 1,130,764 × $0.25/M + (109,870 + 194,361) × $1.50/M = **$0.7390**. Prices are in `code/config/pricing.json`.
- Calls were made on the free tier, with no billing enabled. Billing status is the account owner's setting.
- Final row sources: 488 Gemini-enriched rows, 1 deterministic fallback (case_547, request timed out and not retried), and 11 cases that need no model call.
- The model changed no allocation: Python computes all allocations. 19 Gemini rows kept the deterministic rationale because the model's text failed validation.
- Not included: development runs before the submitted run. Those were a 1-case pilot and two 37-case sample runs, 69 calls in all, about $0.17 paid-equivalent.
