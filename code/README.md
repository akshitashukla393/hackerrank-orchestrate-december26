# Campaign budget agent — "Are the Campaigns Working?"

For each marketing request, the agent books budget across eligible placements and reports the evidence behind
each decision. It writes one row per request to `output.csv` (header and JSON fields per the problem statement).

## Setup

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r code/requirements.txt          # ffmpeg on PATH is optional (video frames for vision)
```

Run from the repository root; the supplied `dataset/` is read only, never modified.

## Reproduce output.csv

Deterministic (no model calls):

```bash
python3 code/main.py --out output.csv --traces code/traces
```

With Gemini reasoning (opt-in; set `GEMINI_API_KEY` in the environment or a git-ignored `.env`, see `.env.example`):

```bash
python3 code/main.py --llm gemini --allow-api --model gemini-3.1-flash-lite --out output.csv --traces code/traces
```

Then evaluate and report usage:

```bash
python3 code/evaluation/main.py --requests dataset/marketing_requests.csv --output output.csv --traces code/traces --report code/evaluation/evaluation.md
python3 code/evaluation/usage.py --traces code/traces --out code/evaluation/usage_report.md
```

Tests (offline): `python3 -m pytest -q code/tests`.

## How it works

1. **Evidence (Python, `agent/data.py`, `agent/planner.py`).** It follows the joins from the request's scopes to
   deliveries, outcome reports, secondary reports, ad limits, A/B tests and video segments. It only uses records
   reported on or before `as_of`, takes the latest snapshot of each, and skips invalid or placeholder rows.
   Missing or pending counts stay `null`.
2. **Metrics and allocation (`agent/metrics.py`, `agent/allocator.py`).** It computes the primary metric and the
   secondary-limit check for each placement; a result exactly at the limit passes. It then allocates the budget
   under scope caps (shared across ads), ad limits, eligibility and the conditions parsed from the request
   (`agent/rules.py`). It tries greedy, MILP (HiGHS), best-single and proportional plans and keeps the best.
3. **Comparisons.** It analyses completed A/B tests by the cutoff: arm spend, outcomes and rates. It finds the
   elements that actually differ between the served ads. A comparison that changes more than one element cannot
   credit a single element. Proposed tests get their cost and fit (budget left after the rollout) computed in Python.
4. **Model step (optional, `agent/enrich.py`, `prompts/`).** Gemini receives a compact evidence pack, plus frames
   or images when the question is visual. It returns booking constraints, creative recommendations, a proposed
   test and a rationale. Python then validates everything:
   - A constraint must quote the request verbatim and can only tighten the plan. It can never re-judge a
     metric limit.
   - Recommendations and tests are kept only when the request asks for them.
   - Timestamps must fall inside the reported video and quoted copy must appear verbatim.
   - A test needs two arms and one specific, isolated variable.
   - Dollar amounts must come from the evidence or the test arithmetic.
   - Anything invalid falls back to the deterministic row, so every row is valid.
5. **Evaluator (`evaluation/`).** It recomputes every metric, cap, eligibility rule, citation date and the test
   arithmetic from the source data. It writes one PASS/PARTIAL/FAIL verdict per case, with reasons and trace
   steps. `compare.py` diffs sample runs against `dataset/sample_output.csv`.

## Cost and reproducibility

- Model calls happen only with `--llm gemini --allow-api`. The defaults are temperature 0, a fixed seed, JSON
  schema output and low thinking.
- Responses are cached by model, prompt version and payload, so re-running makes no new calls. A quota stop
  can be resumed.
- `--max-calls`, `GEMINI_DAILY_LIMIT` and `GEMINI_RPM` cap the calls.
- `--estimate` prints an offline token and cost estimate.
- The model output can vary slightly between fresh runs. The allocations do not: Python computes them, and they
  only change through validated constraints.
- The API key is read only from the environment and redacted from traces, manifests and reports.

## Submitted run

The submitted `output.csv` comes from the Gemini command above (`gemini-3.1-flash-lite`, prompt version
`d6a2f91851b1`), run with:

```bash
GEMINI_MAX_ATTEMPTS=1 GEMINI_RPM=10 GEMINI_DAILY_LIMIT=450 python3 code/main.py --llm gemini --allow-api \
  --model gemini-3.1-flash-lite --out output.csv --traces code/traces --workers 2
```

- The free-tier daily quota ran out before every case was done. The same command was run again twice; the second
  time used `--max-calls 85` and a key from another Google project.
- Each rerun took every earlier answer from the cache and called the model only for cases still on deterministic
  fallback.
- Result: 488 Gemini-enriched rows, 1 deterministic fallback (a timed-out request), and 11 cases that need no model
  call.
- Evaluator: 473 PASS / 27 PARTIAL / 0 FAIL. The PARTIALs are requests for a proposed test where no test passed
  validation.
- Totals across the three invocations: 493 requests, about $0.74 paid-equivalent. See
  `evaluation/usage_report.md`.
- `traces/` holds the scored per-case traces, `run_manifest.json` and `llm_calls.jsonl` of the final invocation.
- A fresh rerun without the cache can produce slightly different creative text, tests and rationales. Allocations,
  metrics and test costs are computed in Python and do not change.
