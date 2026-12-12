"""Field-by-field comparison of agent rows against the worked sample plans.

Every mismatch gets an explanation derived from the data (never from case ids):
the evaluator recomputes the disputed value and reports which side matches the
evidence at the cutoff, or which pipeline stage is responsible for the field.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass, field

from agent import rules
from agent.data import Dataset
from agent.metrics import OUTPUT_STATUS, case_pairs

LLM_FIELDS_NOTE = "requires request interpretation / writing (LLM stage not run in this deterministic build)"


@dataclass
class FieldResult:
    field: str
    match: bool
    detail: str = ""
    explanation: str = ""
    category: str = ""


@dataclass
class CaseComparison:
    case_id: str
    results: list[FieldResult] = field(default_factory=list)

    def add(self, *a, **k):
        self.results.append(FieldResult(*a, **k))


def _j(s):
    try:
        return json.loads(s)
    except Exception:  # noqa: BLE001
        return []


def _round(x):
    return None if x is None else round(float(x), 2)


def compare_case(ds: Dataset, req: dict, mine: dict, gold: dict) -> CaseComparison:
    cc = CaseComparison(req["case_id"])
    uv, _ = rules.unit_values(ds, req)
    pairs = {p.key: p for p in case_pairs(ds, req, uv)}
    future = {p.key: p for p in case_pairs(ds, {**req, "as_of": "9999-12-31"}, uv)}

    # ---- allocations & unallocated
    ma = sorted((a["ad_variant_id"], a["scope"]["scope_id"], _round(a["allocation_usd"])) for a in _j(mine["allocations_json"]))
    ga = sorted((a["ad_variant_id"], a["scope"]["scope_id"], _round(a["allocation_usd"])) for a in _j(gold["allocations_json"]))
    cc.add("allocations", ma == ga, f"agent {ma} / gold {ga}",
           "" if ma == ga else "allocation differs; see evaluator objective check", "" if ma == ga else "decision")
    mu, gu = _round(mine["unallocated_budget_usd"]), _round(gold["unallocated_budget_usd"])
    cc.add("unallocated_budget_usd", mu == gu, f"agent {mu} / gold {gu}", "", "" if mu == gu else "decision")
    order_m, order_g = [a[:2] for a in _order(mine)], [a[:2] for a in _order(gold)]
    if ma == ga and order_m != order_g:
        cc.add("allocation order", False, f"agent {order_m} / gold {order_g}",
               "same placements and amounts listed in a different order (contract does not define an order)", "cosmetic")

    # ---- decision metrics
    md = {(m["scope"]["scope_id"], m["ad_variant_id"]): m for m in _j(mine["decision_metrics_json"])}
    gd = {(m["scope"]["scope_id"], m["ad_variant_id"]): m for m in _j(gold["decision_metrics_json"])}
    only_m, only_g = sorted(set(md) - set(gd)), sorted(set(gd) - set(md))
    for k in only_m:
        p = pairs.get(k)
        why = (f"gold omits this pair; evidence: outcome {p.outcome_status}, secondary {p.sec_status}, "
               f"fundable={p.fundable_reason() or 'yes'}" if p else "pair has no evidence")
        cc.add(f"metrics coverage {k[1]}@{k[0]}", False, "reported by agent only", why, "coverage")
    for k in only_g:
        p = pairs.get(k)
        why = ("agent did not report this pair: " + (f"scope eligible={p.eligible}, ad source={p.ad_source}" if p else
               "no delivery visible by the cutoff"))
        cc.add(f"metrics coverage {k[1]}@{k[0]}", False, "reported by gold only", why, "coverage")
    n_ok = 0
    for k in sorted(set(md) & set(gd)):
        m, g = md[k], gd[k]
        diffs = []
        for blk in ("primary", "secondary"):
            for f in ("value", "status") + (("meets_limit",) if blk == "secondary" else ()):
                mv, gv = m[blk].get(f), g[blk].get(f)
                if f == "value":
                    same = (mv is None and gv is None) or (mv is not None and gv is not None and abs(float(mv) - float(gv)) <= 0.011)
                else:
                    same = mv == gv
                if not same:
                    diffs.append((blk, f, mv, gv))
        for f in ("spend_usd", "qualifying_outcomes"):
            if f in g and f in m and _round(m[f]) != _round(g[f]):
                diffs.append(("pair", f, m[f], g[f]))
        if not diffs:
            n_ok += 1
            continue
        for blk, f, mv, gv in diffs:
            cc.add(f"metric {k[1]}@{k[0]} {blk}.{f}", False, f"agent {mv} / gold {gv}",
                   _explain_metric(req, pairs.get(k), future.get(k), blk, f, mv, gv), "metric")
    cc.add("decision metrics (shared pairs)", True, f"{n_ok}/{len(set(md) & set(gd))} pairs identical on value/status/meets_limit")

    # ---- comparisons
    mc, gc = _j(mine["comparisons_json"]), _j(gold["comparisons_json"])
    m_an = {c["comparison_id"]: c for c in mc if c.get("status") == "analyzed"}
    g_an = {c["comparison_id"]: c for c in gc if c.get("status") == "analyzed"}
    for cid in sorted(set(m_an) | set(g_an)):
        if cid not in g_an:
            cc.add(f"comparison {cid}", False, "analyzed by agent only",
                   "gold does not report this completed comparison although it is visible by the cutoff", "coverage")
        elif cid not in m_an:
            cc.add(f"comparison {cid}", False, "analyzed by gold only", "agent did not retrieve it", "coverage")
        else:
            a, b = m_an[cid], g_an[cid]
            same_arms = sorted(a["arms"]) == sorted(b["arms"])
            ov = _overlap(a.get("varied", []), b.get("varied", []))
            oh = _overlap(a.get("held_fixed", []), b.get("held_fixed", []))
            cc.add(f"comparison {cid} arms", same_arms, f"agent {a['arms']} / gold {b['arms']}", "", "" if same_arms else "comparison")
            ok = ov >= 0.5 and oh >= 0.5
            if ok:
                expl, cat = "", ""
            elif ov == 0:
                expl, cat = ("agent and gold name different changed elements; check whether the agent credits a single "
                             "element the test does not isolate"), "comparison"
            else:
                expl, cat = "partial wording overlap; agent derives 'varied' from the served ad diff", "wording"
            cc.add(f"comparison {cid} varied/held_fixed", ok,
                   f"token overlap varied={ov:.2f}, held_fixed={oh:.2f}; agent varied {a.get('varied')} / gold {b.get('varied')}",
                   expl, cat)
    n_mp = sum(c.get("status") == "proposed" for c in mc)
    n_gp = sum(c.get("status") == "proposed" for c in gc)
    if n_mp != n_gp:
        cc.add("proposed tests", False, f"agent {n_mp} / gold {n_gp}", LLM_FIELDS_NOTE, "llm_stage")
    elif n_gp:
        cc.add("proposed tests", True, f"{n_gp} proposed")

    # ---- creative
    mr, gr = _j(mine["creative_recommendations_json"]), _j(gold["creative_recommendations_json"])
    if len(mr) != len(gr):
        cc.add("creative recommendations", False, f"agent {len(mr)} / gold {len(gr)}",
               LLM_FIELDS_NOTE if len(mr) < len(gr) else "agent recommends more creative changes than gold", "llm_stage")
    elif gr:
        same = sorted(r.get("ad_variant_id") or "" for r in mr) == sorted(r.get("ad_variant_id") or "" for r in gr)
        cc.add("creative recommendations", same, f"ads agent {[r.get('ad_variant_id') for r in mr]} / gold {[r.get('ad_variant_id') for r in gr]}",
               "" if same else "different base ad chosen for the edit", "" if same else "creative")

    # ---- evidence refs
    me = {r["source_id"] for r in _j(mine["evidence_refs_json"])}
    ge = {r["source_id"] for r in _j(gold["evidence_refs_json"])}
    miss = ge - me
    recall = 1 - len(miss) / len(ge) if ge else 1.0
    kinds = Counter(re.sub(r"_\d+$", "", s) for s in miss)
    expl = ""
    if miss:
        parts = []
        if kinds.get("video-segment") or kinds.get("ad"):
            parts.append("ad/segment citations back copy, creative or test discussion written by the LLM stage")
        if kinds.get("delivery"):
            parts.append("gold also cites deliveries of unfunded pairs for context; agent cites deliveries of funded pairs only")
        if kinds.get("campaign") or kinds.get("ad-limit") or kinds.get("outcome-report") or kinds.get("secondary-report"):
            parts.append("record-level citations not emitted for these pairs")
        expl = "; ".join(parts) or "citation selection differs"
    cc.add("evidence_refs recall of gold ids", not miss, f"recall {recall:.2f}; missing {dict(kinds)}; agent extra {len(me - ge)}",
           expl, "" if not miss else "citations")
    cc.add("rationale present", bool(mine["rationale"].strip()), "free text; wording not graded",
           "" if mine["rationale"].strip() else "empty rationale", "")
    return cc


def _order(row):
    return [(a["ad_variant_id"], a["scope"]["scope_id"], a["allocation_usd"]) for a in _j(row["allocations_json"])]


def _overlap(a: list, b: list) -> float:
    ta = set(re.findall(r"[a-z]+", " ".join(a).lower())) - {"and", "the", "of", "versus", "vs", "only"}
    tb = set(re.findall(r"[a-z]+", " ".join(b).lower())) - {"and", "the", "of", "versus", "vs", "only"}
    if not ta and not tb:
        return 1.0
    return len(ta & tb) / max(1, len(ta | tb))


def _explain_metric(req, p, pf, blk, f, mv, gv) -> str:
    if p is None:
        return "pair not recomputable"
    truth = {("primary", "value"): p.primary_value, ("secondary", "value"): p.sec_value,
             ("primary", "status"): OUTPUT_STATUS[p.primary_status], ("secondary", "status"): OUTPUT_STATUS[p.sec_status],
             ("secondary", "meets_limit"): p.meets_limit, ("pair", "spend_usd"): p.spend_usd,
             ("pair", "qualifying_outcomes"): p.outcomes}.get((blk, f))
    later = None
    if pf is not None:
        later = {("primary", "value"): pf.primary_value, ("secondary", "value"): pf.sec_value,
                 ("secondary", "status"): OUTPUT_STATUS[pf.sec_status], ("secondary", "meets_limit"): pf.meets_limit,
                 ("pair", "qualifying_outcomes"): pf.outcomes}.get((blk, f))
    def eq(a, b):
        if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
            return abs(a - b) <= 0.011
        return a == b
    if eq(mv, truth) and later is not None and eq(gv, later) and not eq(gv, truth):
        return "gold value equals a record published after the cutoff; agent uses evidence visible at as_of"
    if eq(mv, truth):
        return f"agent matches recomputation at the cutoff ({truth}); gold differs"
    if eq(gv, truth):
        return f"gold matches recomputation at the cutoff ({truth}); AGENT BUG"
    if isinstance(mv, (int, float)) and isinstance(gv, (int, float)) and abs(mv - gv) < 0.06:
        return "rounding difference"
    return f"unexplained: recomputed {truth}"
