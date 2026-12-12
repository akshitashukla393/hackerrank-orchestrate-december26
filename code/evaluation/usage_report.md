# Usage report

- Run id: `20261212T170304Z`; requests file: `dataset/marketing_requests.csv`; rows written: 500/500; errors: 0
- Provider: `none`; model: `none`; prompt version: `3d3d99ecaecf`; git commit: `6048921f2957`; dataset fingerprint: `ce07a038deb0a43e over 43 files`
- Config: `{"allow_api": false, "cache_dir": "code/.cache/llm", "llm_scope": "all", "max_calls": null, "provider": "none", "workers": 4}`

## Actual model usage (from provider usage metadata)

No model calls were made in this run (provider `none`, or every case was deterministic). Token usage and cost are therefore 0.

Per-case LLM status: disabled=500

## Offline estimate for the full request file (no network calls; not actual usage)

- Scope `all`: 490 of 500 cases need a model call; 10 are answered deterministically. Visual input for 106 cases (211 assets, 471 images/frames).
- Input tokens per call: mean 2,086, p90 3,715, max 8,330.
- Expected with 10% retry overhead: 539 requests, 1,124,354 input tokens, 619,850 output tokens incl. thinking.

| model | paid-equivalent USD | per call | assumed free tier (RPM/RPD) | free-tier days | minutes at free RPM |
|---|---:|---:|---|---:|---:|
| gemini-3.1-flash-lite | 1.211 | 0.00225 | 15/500 | 2 | 35.9 |
| gemini-3.8-flash | 3.168 | 0.00588 | 5/20 | 27 | 107.8 |

Assumptions: {"chars_per_token": 4.0, "image_tokens": 560, "image_tokens_note": "conservative: requests use media_resolution LOW (about 280 tokens per image on Gemini 3 models); 560 is the medium level", "output_tokens_per_call": 650, "thinking_tokens_per_call": 500, "retry_overhead": 0.1, "network_calls_made": 0}. Prices: Paid-tier USD per 1M tokens (thinking tokens billed as output). Third-party readings gathered 2026-12-12 via web search because ai.google.dev was not reachable from the build environment; verify on the official pricing page and in AI Studio before relying on them. Free-tier limits are per project and reset at midnight Pacific.
