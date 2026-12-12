"""Offline request/token/cost estimate for a run. Makes no network calls of any kind.

Builds the exact prompt every case would send (same selection rule, evidence pack and visual assets as a live
run), counts text tokens with a chars-per-token heuristic, counts images at a fixed per-image token cost, and
prices the result with ``code/config/pricing.json``.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from pathlib import Path

from . import media
from .allocator import allocate
from .enrich import build_pack, needs_llm, render
from .llm.base import load_pricing
from .planner import analyze_comparisons, gather
from .trace import Tracer


def _pct(xs: list[int], q: float) -> int:
    if not xs:
        return 0
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(math.ceil(q * len(xs))) - 1)]


def estimate_run(ds, reqs: list[dict], prompts_dir: Path, model: str, scope: str = "all") -> dict:
    pricing = load_pricing()
    est = pricing["estimate"]
    cpt, img_tok = est["chars_per_token"], est["image_tokens"]
    out_tok, think_tok, retry = est["output_tokens_per_call"], est["thinking_tokens_per_call"], est["retry_overhead"]
    per_case, reasons, asset_reasons = [], Counter(), Counter()
    n_visual_cases = n_assets = n_images = 0
    for req in reqs:
        tr = Tracer(req["case_id"], "estimate")
        ev = gather(ds, req, tr)
        res = allocate(ev["pairs"], float(req["budget_usd"]), ev["spec"])
        comps = analyze_comparisons(ds, req, ev, tr)
        need, why = needs_llm(req, comps, scope)
        reasons[why] += 1
        if not need:
            continue
        system, text = render(prompts_dir, build_pack(ds, req, ev, res, comps))
        assets = media.select_assets(ds, req, ev, res, comps)
        imgs = sum(1 if a.kind == "image" else len(a.timestamps_ms) for a in assets)
        if assets:
            n_visual_cases += 1
            n_assets += len(assets)
            n_images += imgs
            for a in assets:
                asset_reasons[re.sub(r"arm \S+ of completed comparison \S+", "arm of a completed comparison", a.reason.split(";")[0])] += 1
        toks = int((len(system) + len(text) + 24 * imgs) / cpt) + imgs * img_tok
        per_case.append({"case_id": req["case_id"], "input_tokens": toks, "images": imgs})
    calls = len(per_case)
    in_tok = sum(c["input_tokens"] for c in per_case)
    exp_requests = math.ceil(calls * (1 + retry))
    exp_in = int(in_tok * (1 + retry))
    exp_out = int(calls * (1 + retry) * (out_tok + think_tok))
    models = {}
    for m, p in pricing["models"].items():
        if m == "fake-model":
            continue
        cost = exp_in / 1e6 * p["input_per_mtok"] + exp_out / 1e6 * p["output_per_mtok"]
        ft = p.get("free_tier", {})
        models[m] = {"paid_equivalent_usd": round(cost, 3), "cost_per_call_usd": round(cost / max(1, exp_requests), 5),
                     "free_tier_assumed": ft,
                     "free_tier_days_needed": math.ceil(exp_requests / ft["rpd"]) if ft.get("rpd") else None,
                     "minutes_at_free_rpm": round(exp_requests / ft["rpm"], 1) if ft.get("rpm") else None,
                     "free_tier_tpm_ok": (max((c["input_tokens"] for c in per_case), default=0) + out_tok + think_tok)
                     * ft.get("rpm", 0) <= ft.get("tpm", 0) if ft else None,
                     "note": p.get("note")}
    tokens = [c["input_tokens"] for c in per_case]
    return {
        "model_default": model, "llm_scope": scope, "n_requests_in_file": len(reqs), "cases_needing_model_call": calls,
        "cases_deterministic_only": len(reqs) - calls, "selection_reasons": dict(reasons),
        "visual": {"cases_with_images": n_visual_cases, "assets": n_assets, "images_or_frames": n_images,
                   "asset_reasons": dict(asset_reasons)},
        "input_tokens_per_call": {"mean": int(in_tok / max(1, calls)), "p90": _pct(tokens, 0.9), "max": max(tokens, default=0)},
        "assumptions": {**est, "network_calls_made": 0},
        "expected_requests_incl_retries": exp_requests, "expected_input_tokens": exp_in,
        "expected_output_tokens_incl_thinking": exp_out, "models": models,
    }
