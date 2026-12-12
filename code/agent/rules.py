"""Deterministic request interpretation.

Extracts allocation constraints from templated request sentences and from the
signed text of ad-limit records in force at the cutoff. Every rule records the
evidence it came from so the trace and evaluator can check it.
"""
from __future__ import annotations

import re
from typing import Any

from .allocator import Spec
from .data import Dataset

MONEY = r"\$?(\d[\d,]*(?:\.\d+)?)"
DATE = r"(\d{4}-\d{2}-\d{2})"


def _num(s: str) -> float:
    return float(s.replace(",", ""))


def unit_values(ds: Dataset, req: dict) -> tuple[dict[str, float], list[dict]]:
    """Per-ad contribution per qualifying outcome, before the request incentive."""
    q, as_of = req["question"], req["as_of"]
    vals: dict[str, float] = {}
    ev: list[dict] = []
    m = re.search(rf"contribution terms published and effective on {DATE} are {MONEY} per qualifying \w+ for (ad_\d+)"
                  rf"(?: and {MONEY} for (ad_\d+))?", q)
    if m:
        if m.group(1) <= as_of:
            vals[m.group(3)] = _num(m.group(2))
            if m.group(5):
                vals[m.group(5)] = _num(m.group(4))
            ev.append({"rule": "question_unit_values", "values": dict(vals), "effective_on": m.group(1)})
        else:
            ev.append({"rule": "question_unit_values_ignored", "reason": f"effective {m.group(1)} after cutoff"})
    for sc in ds.case_scopes(req["case_id"]):
        for lim in ds.scope_limits(sc["scope_id"]):
            rec = ds.ad_limit(sc["scope_id"], lim["ad_id"], as_of)
            if rec.source_id != lim["limit_id"]:
                continue
            mm = re.search(rf"Contribution is {MONEY} per qualifying", lim["reason"])
            if mm and lim["ad_id"] not in vals:
                vals[lim["ad_id"]] = _num(mm.group(1))
                ev.append({"rule": "signed_finance_terms", "ad_id": lim["ad_id"], "value": vals[lim["ad_id"]],
                           "source_id": lim["limit_id"]})
    return vals, ev


def build_spec(ds: Dataset, req: dict) -> tuple[Spec, list[dict]]:
    q, as_of = req["question"], req["as_of"]
    spec = Spec()
    ev: list[dict] = []

    m = re.search(r"Require at least (\d+) confirmed outcomes before funding", q)
    if m:
        spec.min_outcomes = int(m.group(1))
        ev.append({"rule": "min_outcomes", "value": spec.min_outcomes, "text": m.group(0)})

    m = re.search(r"shared cap covers (ad_\d+) and (ad_\d+) together", q)
    if m:
        versions = re.findall(rf"shared cap published and effective on {DATE} (?:was|is) {MONEY}", q)
        live = sorted((dt, _num(v)) for dt, v in versions if dt <= as_of)
        if live:
            spec.group_caps.append((frozenset([m.group(1), m.group(2)]), live[-1][1], f"question, effective {live[-1][0]}"))
            ev.append({"rule": "shared_cap", "ads": [m.group(1), m.group(2)], "cap": live[-1][1],
                       "effective_on": live[-1][0], "ignored_versions": [v for v in versions if v[0] > as_of]})

    if re.search(r"\b(?:Book|Use|Fund|Choose|Reserve) at most one\b", q):
        spec.max_funded_pairs = 1
        ev.append({"rule": "max_funded_pairs", "value": 1})
    if re.search(r"round(?:ing)? (?:the projected count )?down|rounding down", q, re.I):
        spec.floor_projection = True
        ev.append({"rule": "floor_projection"})

    # Signed limit text in force at the cutoff.
    full_budget_alt = bool(re.search(r"full-budget alternatives|complete block|No partial blocks", q))
    for sc in ds.case_scopes(req["case_id"]):
        for lim in ds.scope_limits(sc["scope_id"]):
            rec = ds.ad_limit(sc["scope_id"], lim["ad_id"], as_of)
            if rec.source_id != lim["limit_id"]:
                continue
            reason = lim["reason"]
            key = (sc["scope_id"], lim["ad_id"])
            if "No partial placement" in reason or "indivisible" in reason.lower() or \
                    (full_budget_alt and re.search(r"for this full \$\d", reason)):
                spec.blocks[key] = float(lim["max_spend_usd"])
                ev.append({"rule": "indivisible_block", "pair": list(key), "amount": spec.blocks[key],
                           "source_id": lim["limit_id"]})
    return spec, ev


def test_pricing(req: dict, ds: Dataset | None = None) -> dict[str, Any] | None:
    """Per-arm media floor and one-time fees stated in the request (or signed limit text)."""
    texts = [req["question"]]
    if ds is not None:
        for sc in ds.case_scopes(req["case_id"]):
            for lim in ds.scope_limits(sc["scope_id"]):
                rec = ds.ad_limit(sc["scope_id"], lim["ad_id"], req["as_of"])
                if rec.source_id == lim["limit_id"]:
                    texts.append(lim["reason"])
    for t in texts:
        m = re.search(rf"at least {MONEY} of media per arm(?: plus a one-time {MONEY} setup fee)?", t)
        if m:
            return {"per_arm_usd": _num(m.group(1)), "arms": 2,
                    "fees_usd": _num(m.group(2)) if m.group(2) else 0.0, "text": m.group(0)}
        m = re.search(rf"{MONEY} of media for each arm", t) or re.search(rf"media floor is {MONEY} for each arm", t) \
            or re.search(rf"Media is {MONEY} per arm", t) or re.search(rf"{MONEY}[- ]per[- ]arm", t)
        if m:
            fee = re.search(rf"(?:setup|readout setup|one-time)[^.$]*?{MONEY}", t)
            return {"per_arm_usd": _num(m.group(1)), "arms": 2,
                    "fees_usd": _num(fee.group(1)) if fee else 0.0, "text": m.group(0)}
    return None
