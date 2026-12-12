"""Write evaluation/usage_report.md from a run manifest, its call ledger and (optionally) the offline estimate.

    python3 code/evaluation/usage.py --traces code/traces --estimate /path/estimate.json \
        --out code/evaluation/usage_report.md

Actual token counts come only from the provider's usage metadata recorded in the ledger
(traces/llm_calls.jsonl); estimates are labelled as estimates and never mixed with actuals.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from agent.llm.base import load_pricing, price_of  # noqa: E402
from agent.llm.control import redact  # noqa: E402


def _ledger(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def render(manifest: dict, calls: list[dict], estimate: dict | None) -> str:
    pricing = load_pricing()
    llm = manifest.get("llm") or {}
    L = ["# Usage report", ""]
    L.append(f"- Run id: `{manifest.get('run_id')}`; requests file: `{manifest.get('requests_file')}`; "
             f"rows written: {manifest.get('n_rows')}/{manifest.get('n_requests')}; errors: {len(manifest.get('errors') or {})}")
    fp = manifest.get("dataset_sha256_16")
    if isinstance(fp, dict):
        import hashlib
        fp = hashlib.sha256(json.dumps(fp, sort_keys=True).encode()).hexdigest()[:16] + f" over {len(manifest['dataset_sha256_16'])} files"
    L.append(f"- Provider: `{llm.get('provider')}`; model: `{llm.get('model')}`; prompt version: `{llm.get('prompt_version')}`; "
             f"git commit: `{(manifest.get('git_commit') or '')[:12]}`; dataset fingerprint: `{fp}`")
    L.append(f"- Config: `{json.dumps(manifest.get('config'), sort_keys=True)}`")
    if llm.get("breaker"):
        L.append(f"- Circuit breaker opened: {llm['breaker']}")
    L.append("")
    L.append("## Actual model usage (from provider usage metadata)")
    L.append("")
    if not calls:
        L.append("No model calls were made in this run (provider `none`, or every case was deterministic). "
                 "Token usage and cost are therefore 0.")
    else:
        per: dict[str, dict] = {}
        for c in calls:
            m = per.setdefault(c["model"], Counter())
            m["records"] += 1
            m[c["status"]] += 1
            m["attempts"] += c.get("attempts", 0)
            m["images"] += c.get("images", 0)
            bucket = "fresh" if c["status"] == "ok" else "cached" if c["status"] == "cached" else "failed"
            for k in ("input_tokens", "output_tokens", "thinking_tokens"):
                m[f"{bucket}_{k}"] += c.get(k, 0)
        L.append("| model | fresh calls | cached calls | failed calls | input tok | output tok | thinking tok | images | paid-equivalent USD |")
        L.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
        tot = 0.0
        for model, m in per.items():
            failed = sum(v for k, v in m.items() if k.startswith("error:"))
            fi, fo, ft = m["fresh_input_tokens"] + m["failed_input_tokens"], m["fresh_output_tokens"] + m["failed_output_tokens"], \
                m["fresh_thinking_tokens"] + m["failed_thinking_tokens"]
            cost = price_of(model, fi, fo + ft, pricing)
            tot += cost or 0.0
            L.append(f"| {model} | {m['ok']} | {m['cached']} | {failed} | {fi:,} | {fo:,} | {ft:,} | {m['images']} | "
                     f"{'n/a' if cost is None else f'{cost:.4f}'} |")
        n_fresh = sum(m["ok"] for m in per.values())
        L.append("")
        L.append(f"Total paid-equivalent cost of fresh calls: **${tot:.4f}** "
                 f"({'$' + format(tot / n_fresh, '.5f') + ' per successful call' if n_fresh else 'no successful fresh calls'}). "
                 "Cached calls reuse an earlier response and cost nothing; their original token counts are shown "
                 "separately below. Free-tier calls are billed $0; the paid-equivalent figure is what the same tokens "
                 "would cost on the paid tier.")
        cached = [c for c in calls if c["status"] == "cached"]
        if cached:
            L.append("")
            L.append(f"Cached responses reused: {len(cached)} (original tokens: input "
                     f"{sum(c['input_tokens'] for c in cached):,}, output+thinking "
                     f"{sum(c['output_tokens'] + c['thinking_tokens'] for c in cached):,}).")
        errs = Counter(c["status"] for c in calls if c["status"].startswith("error:"))
        if errs:
            L.append("")
            L.append("Failed or skipped calls by kind: " + ", ".join(f"{k[6:]}={v}" for k, v in errs.most_common()))
    st = Counter((manifest.get("llm_status") or {}).values())
    if st:
        L.append("")
        L.append("Per-case LLM status: " + ", ".join(f"{k}={v}" for k, v in sorted(st.items())))
    for e in (manifest.get("usage") or {}).get("events", []):
        L.append(f"- event: {e.get('kind')} {json.dumps({k: v for k, v in e.items() if k not in ('kind', 'ts')})}")
    if estimate:
        L += ["", "## Offline estimate for the full request file (no network calls; not actual usage)", ""]
        L.append(f"- Scope `{estimate.get('llm_scope')}`: {estimate['cases_needing_model_call']} of "
                 f"{estimate['n_requests_in_file']} cases need a model call; {estimate['cases_deterministic_only']} are "
                 f"answered deterministically. Visual input for {estimate['visual']['cases_with_images']} cases "
                 f"({estimate['visual']['assets']} assets, {estimate['visual']['images_or_frames']} images/frames).")
        ip = estimate["input_tokens_per_call"]
        L.append(f"- Input tokens per call: mean {ip['mean']:,}, p90 {ip['p90']:,}, max {ip['max']:,}.")
        L.append(f"- Expected with {int(estimate['assumptions']['retry_overhead'] * 100)}% retry overhead: "
                 f"{estimate['expected_requests_incl_retries']} requests, {estimate['expected_input_tokens']:,} input tokens, "
                 f"{estimate['expected_output_tokens_incl_thinking']:,} output tokens incl. thinking.")
        L.append("")
        L.append("| model | paid-equivalent USD | per call | assumed free tier (RPM/RPD) | free-tier days | minutes at free RPM |")
        L.append("|---|---:|---:|---|---:|---:|")
        for m, v in estimate["models"].items():
            ft = v.get("free_tier_assumed") or {}
            L.append(f"| {m} | {v['paid_equivalent_usd']:.3f} | {v['cost_per_call_usd']:.5f} | {ft.get('rpm')}/{ft.get('rpd')} | "
                     f"{v['free_tier_days_needed']} | {v['minutes_at_free_rpm']} |")
        L.append("")
        L.append(f"Assumptions: {json.dumps(estimate['assumptions'])}. Prices: {pricing.get('note')}")
    return redact("\n".join(L) + "\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--traces", default=str(HERE.parent / "traces"))
    ap.add_argument("--estimate", default=None)
    ap.add_argument("--out", default=str(HERE / "usage_report.md"))
    a = ap.parse_args(argv)
    t = Path(a.traces)
    manifest = json.loads((t / "run_manifest.json").read_text(encoding="utf-8"))
    est = json.loads(Path(a.estimate).read_text(encoding="utf-8")) if a.estimate else None
    Path(a.out).write_text(render(manifest, _ledger(t / "llm_calls.jsonl"), est), encoding="utf-8")
    print(f"wrote {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
