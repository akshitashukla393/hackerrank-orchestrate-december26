"""Deterministic evaluator: re-derives every claim in an output row from the source data.

The evaluator reuses only the *data access* layer (cutoff-aware record selection) and the
allocation model for the optimality check; it never trusts the values written in the row.
Each check yields pass / warn / fail / info. Verdict per case:
    FAIL    any fail       (hard violation: budget, caps, eligibility, cutoff, wrong numbers)
    PARTIAL any warn       (soft issue: suboptimal plan, missing citation, unverifiable claim)
    PASS    otherwise
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from typing import Any

from agent.allocator import allocate
from agent.data import CONFIRMED, Dataset
from agent.metrics import OUTPUT_STATUS, case_pairs, meets
from agent.output import HEADER, JSON_COLS
from agent import rules

PASS, WARN, FAIL, INFO = "pass", "warn", "fail", "info"
TOL_MONEY = 0.011
VALID_STATUS = {"confirmed", "pending", "unavailable", "partial_window", "projected"}
UNIT = {"cost_per_outcome": "USD", "max_confirmed_outcomes": "count", "net_value": "USD"}


@dataclass
class Check:
    name: str
    category: str      # Evidence | Reasoning | Decision | Format
    status: str
    detail: str = ""


@dataclass
class CaseVerdict:
    case_id: str
    checks: list[Check] = field(default_factory=list)
    trace_steps: list[str] = field(default_factory=list)

    def add(self, name, category, status, detail=""):
        self.checks.append(Check(name, category, status, detail))

    @property
    def verdict(self) -> str:
        st = {c.status for c in self.checks}
        return "FAIL" if FAIL in st else "PARTIAL" if WARN in st else "PASS"

    def reason(self) -> str:
        bad = [c for c in self.checks if c.status == FAIL] or [c for c in self.checks if c.status == WARN]
        if not bad:
            n = sum(c.status == PASS for c in self.checks)
            return f"All {n} checks passed."
        return "; ".join(f"[{c.category}] {c.name}: {c.detail}" for c in bad[:4]) + \
            (f" (+{len(bad) - 4} more)" if len(bad) > 4 else "")

    def counts(self) -> dict[str, int]:
        out = {PASS: 0, WARN: 0, FAIL: 0, INFO: 0}
        for c in self.checks:
            out[c.status] += 1
        return out


# --------------------------------------------------------------------------- source index
class SourceIndex:
    """Every citable id in the dataset with the date it became visible."""

    def __init__(self, ds: Dataset):
        self.ds = ds
        self.kind: dict[str, str] = {}
        self.date: dict[str, str | None] = {}
        self.scope_of: dict[str, str | None] = {}
        for sid, s in ds.scopes.items():
            self._add(sid, "scope", None, sid)
        for aid in ds.ads:
            self._add(aid, "ad", None, None)
        for did, d in ds.deliveries.items():
            self._add(did, "delivery", d["delivery_date"], d["scope_id"])
        for did, rows in ds._out.items():
            for r in rows:
                self._add(r["report_id"], "outcome_report", r["reported_on"], ds.deliveries[did]["scope_id"])
        for did, rows in ds._sec.items():
            for r in rows:
                self._add(r["report_id"], "secondary_report", r["reported_on"], ds.deliveries[did]["scope_id"])
        for (sid, _), rows in ds._limits.items():
            for r in rows:
                self._add(r["limit_id"], "ad_limit", max(r["reported_on"], r["effective_on"]), sid)
        for cid, rows in ds._ab.items():
            self._add(cid, "ab_test", min(r["reported_on"] for r in rows), None)
        for did, rows in ds._seg.items():
            for r in rows:
                self._add(r["segment_report_id"], "video_segment", r["reported_on"], ds.deliveries[did]["scope_id"])
        for cid in ds.briefs:
            self._add(cid, "campaign", None, None)

    def _add(self, sid, kind, date, scope):
        self.kind[sid], self.date[sid], self.scope_of[sid] = kind, date, scope


# --------------------------------------------------------------------------- helpers
def _load(row: dict, col: str):
    try:
        v = json.loads(row[col])
    except Exception:  # noqa: BLE001
        return None
    return v if isinstance(v, list) and all(isinstance(x, dict) for x in v) else None


def _close(a, b, tol=0.011) -> bool:
    if a is None or b is None:
        return a is None and b is None
    return abs(float(a) - float(b)) <= tol + 1e-9 * max(1.0, abs(float(b)))


_TS = re.compile(r"(\d{1,2}):(\d{2}(?:\.\d+)?)")


def _timestamps_ms(ref: str) -> list[int]:
    return [int(round((int(m) * 60 + float(s)) * 1000)) for m, s in _TS.findall(ref or "")]


def _norm(s: str) -> str:
    s = (s or "").replace("’", "'").replace("“", '"').replace("”", '"').replace(" ", " ")
    return re.sub(r"\s+", " ", s).strip().lower()


# --------------------------------------------------------------------------- main entry
def check_case(ds: Dataset, idx: SourceIndex, req: dict, row: dict, trace: list[dict] | None = None) -> CaseVerdict:
    v = CaseVerdict(req["case_id"])
    as_of, budget = req["as_of"], float(req["budget_usd"])

    # ---------------- format
    if list(row.keys()) != HEADER:
        v.add("header", "Format", FAIL, f"columns {list(row.keys())} != contract")
    parsed = {}
    for c in JSON_COLS:
        val = _load(row, c)
        if val is None:
            v.add(f"{c} structure", "Format", FAIL, "not a JSON array of objects")
        elif "\n" in row[c]:
            v.add(f"{c} structure", "Format", FAIL, "JSON cell is not single-line")
        parsed[c] = val or []
    if not str(row.get("rationale", "")).strip():
        v.add("rationale", "Format", FAIL, "empty rationale")
    if not any(c.category == "Format" for c in v.checks):
        v.add("output contract", "Format", PASS, "header, compact JSON arrays of objects, rationale present")
    if row.get("case_id") != req["case_id"]:
        v.add("case_id", "Format", FAIL, "row case_id does not match request")

    # ---------------- recompute truth
    uv, _ = rules.unit_values(ds, req)
    pairs = {p.key: p for p in case_pairs(ds, req, uv)}
    spec, _ = rules.build_spec(ds, req)
    scopes = {s["scope_id"]: s for s in ds.case_scopes(req["case_id"])}

    _check_allocations(v, req, row, parsed["allocations_json"], pairs, scopes, spec, budget)
    _check_metrics(v, req, parsed["decision_metrics_json"], pairs, scopes)
    _check_evidence(v, req, idx, parsed["evidence_refs_json"], parsed["allocations_json"], pairs, scopes, as_of)
    _check_comparisons(v, ds, req, idx, parsed["comparisons_json"], budget, parsed["allocations_json"])
    _check_creative(v, ds, idx, parsed["creative_recommendations_json"], as_of)
    _check_request_coverage(v, req, parsed)
    if trace is not None:
        _check_trace(v, req, trace, pairs)
    return v


# Phrases that ask for a deliverable beyond the allocation.
_ASK_TEST = re.compile(r"\b(propose|recommend|draft|sketch|design|specify|suggest)\b[^.?]*\b(test|comparison|experiment|a/b)\b"
                       r"|\bfollow-up\b|\btestable\b|\bexperiment\b|\bhow would you test\b|\bwhat to test\b|\btest a single\b", re.I)
_ASK_CREATIVE = re.compile(r"\b(creative brief|new creative|opening edit|single (?:opening|creative) edit|rewrite|"
                           r"testable sentence|timestamp|cut that opens|recommend a (?:single )?(?:opening|edit))\b", re.I)


def _check_request_coverage(v, req, parsed):
    """Soft check: does the row contain the deliverables the question explicitly asks for?"""
    q = req["question"]
    missing = []
    if _ASK_TEST.search(q) and not any(c.get("status") == "proposed" for c in parsed["comparisons_json"]):
        missing.append("question asks for a proposed test but none is given")
    # A proposed creative test also needs the creative element it changes (as in every worked sample).
    if (_ASK_CREATIVE.search(q) or _ASK_TEST.search(q)) and not parsed["creative_recommendations_json"]:
        missing.append("question asks for a creative edit/reference but none is given")
    v.add("request deliverables covered", "Reasoning", WARN if missing else PASS,
          "; ".join(missing) if missing else "no extra deliverable requested, or it is present")


# --------------------------------------------------------------------------- decision
def _check_allocations(v, req, row, allocs, pairs, scopes, spec, budget):
    try:
        un = float(row["unallocated_budget_usd"])
    except (TypeError, ValueError):
        v.add("unallocated is numeric", "Decision", FAIL, repr(row.get("unallocated_budget_usd")))
        return
    total = 0.0
    used_scope: dict[str, float] = {}
    used_group = [0.0] * len(spec.group_caps)
    bad = []
    alloc_list = []
    for a in allocs:
        try:
            ad, sc, usd = a["ad_variant_id"], a["scope"]["scope_id"], float(a["allocation_usd"])
        except (KeyError, TypeError, ValueError):
            v.add("allocation entry keys", "Format", FAIL, f"malformed entry {a}")
            continue
        alloc_list.append((sc, ad, usd))
        total += usd
        if usd <= 0:
            bad.append(f"{ad}@{sc} non-positive amount")
        s = scopes.get(sc)
        if s is None:
            bad.append(f"{sc} is not a scope of {req['case_id']}")
            continue
        if not s["eligible"]:
            bad.append(f"{sc} is not eligible")
        p = pairs.get((sc, ad))
        if p is None:
            bad.append(f"{ad} has no delivery evidence in {sc} by the cutoff")
            continue
        if p.ad_source != "campaign":
            bad.append(f"{ad} is a peer ad")
        if p.ad_limit is not None and usd > p.ad_limit + TOL_MONEY:
            bad.append(f"{ad}@{sc} ${usd} exceeds in-force ad limit ${p.ad_limit} ({p.ad_limit_ref})")
        if p.key in spec.blocks and abs(usd - spec.blocks[p.key]) > TOL_MONEY:
            bad.append(f"{ad}@{sc} must be booked as a whole ${spec.blocks[p.key]} block")
        if p.outcome_status != CONFIRMED or p.primary_value is None:
            bad.append(f"{ad}@{sc} funded without a confirmed primary result ({p.outcome_status})")
        if p.sec_status != CONFIRMED:
            bad.append(f"{ad}@{sc} funded while secondary metric is {OUTPUT_STATUS[p.sec_status]}")
        elif p.meets_limit is not True:
            bad.append(f"{ad}@{sc} funded but misses the secondary limit ({p.sec_value:.2f}%)")
        if spec.min_outcomes is not None and (p.outcomes or 0) < spec.min_outcomes:
            bad.append(f"{ad}@{sc} has fewer than {spec.min_outcomes} confirmed outcomes")
        used_scope[sc] = used_scope.get(sc, 0.0) + usd
        for i, (g, cap, _) in enumerate(spec.group_caps):
            if ad in g:
                used_group[i] += usd
    for sc, u in used_scope.items():
        cap = scopes[sc]["max_spend_usd"]
        if cap is not None and u > cap + TOL_MONEY:
            bad.append(f"{sc} total ${u:.2f} exceeds scope cap ${cap}")
    for i, (g, cap, src) in enumerate(spec.group_caps):
        if used_group[i] > cap + TOL_MONEY:
            bad.append(f"shared cap for {sorted(g)} exceeded (${used_group[i]:.2f} > ${cap})")
    if spec.max_funded_pairs is not None and len(alloc_list) > spec.max_funded_pairs:
        bad.append(f"{len(alloc_list)} placements funded; request allows at most {spec.max_funded_pairs}")
    v.add("eligibility, caps and fundability", "Decision", FAIL if bad else PASS, "; ".join(bad) or
          f"{len(alloc_list)} funded placement(s) within scope caps, ad limits and request constraints")
    rec = abs(total + un - budget) <= TOL_MONEY and un >= -TOL_MONEY
    v.add("budget reconciliation", "Decision", PASS if rec else FAIL,
          f"allocated ${total:.2f} + unallocated ${un:.2f} vs budget ${budget:.2f}")
    if bad or not rec:
        return
    # Optimality relative to the constant-rate model (soft).
    res = allocate(list(pairs.values()), budget, spec)
    prob = res["problem"]
    ok, val, why = prob.evaluate(alloc_list)
    best = res["chosen"].objective_value
    if not ok:
        v.add("plan objective", "Decision", WARN, f"plan not evaluable under the model: {why}")
    elif val + 1e-6 < best:
        v.add("plan objective", "Decision", WARN,
              f"objective {val:.3f} below best feasible {best:.3f} ({res['chosen'].strategy}); "
              f"best plan {[(a, s, u) for s, a, u in res['chosen'].allocations]}")
    else:
        v.add("plan objective", "Decision", PASS, f"objective {val:.3f} equals best feasible {best:.3f}")


# --------------------------------------------------------------------------- reasoning: metrics
def _check_metrics(v, req, dms, pairs, scopes):
    op, limit = req["secondary_operator"], float(req["secondary_limit_pct"])
    errs, seen = [], set()
    for m in dms:
        try:
            key = (m["scope"]["scope_id"], m["ad_variant_id"])
            prim, sec = m["primary"], m["secondary"]
        except (KeyError, TypeError):
            errs.append(f"malformed metric entry {str(m)[:80]}")
            continue
        seen.add(key)
        p = pairs.get(key)
        if p is None:
            errs.append(f"{key[1]}@{key[0]} has no delivery evidence for this case by the cutoff")
            continue
        tag = f"{key[1]}@{key[0]}"
        if prim.get("name") != req["objective"]:
            errs.append(f"{tag} primary name {prim.get('name')} != objective {req['objective']}")
        for blk, st in (("primary", prim.get("status")), ("secondary", sec.get("status"))):
            if st not in VALID_STATUS:
                errs.append(f"{tag} {blk} status {st!r} not in contract vocabulary")
        if p.primary_value is None:
            if prim.get("value") == 0:
                errs.append(f"{tag} missing primary reported as 0 (true status {p.primary_status})")
            elif prim.get("value") is not None and prim.get("status") == "confirmed":
                errs.append(f"{tag} primary value {prim.get('value')} reported as confirmed but evidence is {p.primary_status}")
        elif not _close(prim.get("value"), p.primary_value, max(0.011, abs(p.primary_value) * 0.0006)):
            errs.append(f"{tag} primary {prim.get('value')} != recomputed {p.primary_value:.4f}")
        if "spend_usd" in m and m["spend_usd"] is not None and not _close(m["spend_usd"], p.spend_usd):
            errs.append(f"{tag} spend {m['spend_usd']} != {p.spend_usd}")
        if "qualifying_outcomes" in m and m["qualifying_outcomes"] != p.outcomes:
            if m["qualifying_outcomes"] == 0 and p.outcomes is None:
                errs.append(f"{tag} missing outcomes reported as 0")
            else:
                errs.append(f"{tag} outcomes {m['qualifying_outcomes']} != recomputed {p.outcomes}")
        if sec.get("name") != req["secondary_metric"]:
            errs.append(f"{tag} secondary name {sec.get('name')} != {req['secondary_metric']}")
        if sec.get("operator") != op or not _close(sec.get("limit"), limit, 1e-6):
            errs.append(f"{tag} secondary limit {sec.get('operator')} {sec.get('limit')} != {op} {limit}")
        if p.sec_value is None:
            if sec.get("value") == 0:
                errs.append(f"{tag} missing secondary reported as 0 (true status {p.sec_status})")
            elif sec.get("value") is not None:
                errs.append(f"{tag} secondary value {sec.get('value')} but evidence is {p.sec_status}")
            if sec.get("meets_limit") is not None:
                errs.append(f"{tag} meets_limit must be null when the secondary is {p.sec_status}")
        else:
            if not _close(sec.get("value"), p.sec_value, 0.011):
                errs.append(f"{tag} secondary {sec.get('value')} != recomputed {p.sec_value:.4f}")
            if sec.get("meets_limit") is not meets(p.sec_value, op, limit):
                errs.append(f"{tag} meets_limit {sec.get('meets_limit')} wrong for {p.sec_value:.2f}% {op} {limit}%")
            for k, truth in (("numerator", p.sec_numerator), ("denominator", p.sec_denominator)):
                if k in sec and sec[k] is not None and sec[k] != truth:
                    errs.append(f"{tag} secondary {k} {sec[k]} != {truth}")
        exp_status = OUTPUT_STATUS[p.sec_status]
        if sec.get("status") != exp_status and not (sec.get("status") == "projected"):
            errs.append(f"{tag} secondary status {sec.get('status')} != evidence status {exp_status}")
    v.add("decision metrics recomputed from source", "Reasoning", FAIL if errs else PASS,
          "; ".join(errs[:6]) + (f" (+{len(errs) - 6} more)" if len(errs) > 6 else "") if errs else
          f"{len(dms)} metric entries match recomputation")
    # Coverage: every eligible campaign pair that could have been funded should be reported.
    relevant = [k for k, p in pairs.items() if p.eligible and p.ad_source == "campaign"]
    missing = [f"{a}@{s}" for s, a in relevant if (s, a) not in seen]
    v.add("decision metrics coverage", "Reasoning", WARN if missing else PASS,
          f"eligible pairs not reported: {missing[:6]}" if missing else f"{len(relevant)} eligible pairs reported")


# --------------------------------------------------------------------------- evidence
def _check_evidence(v, req, idx, refs, allocs, pairs, scopes, as_of):
    unknown, future, foreign = [], [], []
    cited = set()
    for r in refs:
        sid = r.get("source_id")
        if not isinstance(sid, str):
            unknown.append(repr(sid))
            continue
        cited.add(sid)
        if sid == req["case_id"]:
            continue
        if sid not in idx.kind:
            unknown.append(sid)
            continue
        dt = idx.date.get(sid)
        if dt and dt > as_of:
            future.append(f"{sid} ({dt})")
        sc = idx.scope_of.get(sid)
        if sc and idx.kind[sid] != "ad" and sc not in scopes and idx.ds.scopes.get(sc, {}).get("case_id") is not None:
            foreign.append(sid)
    v.add("cited sources exist", "Evidence", FAIL if unknown else PASS,
          f"unknown ids {unknown[:6]}" if unknown else f"{len(refs)} citations resolve")
    v.add("citations respect cutoff", "Evidence", FAIL if future else PASS,
          f"published after {as_of}: {future[:6]}" if future else f"no citation is dated after {as_of}")
    v.add("citations belong to this case", "Evidence", FAIL if foreign else PASS,
          f"records from another client's scopes: {foreign[:6]}" if foreign else "all scoped citations belong to the case")
    missing = []
    for a in allocs:
        try:
            p = pairs.get((a["scope"]["scope_id"], a["ad_variant_id"]))
        except (KeyError, TypeError):
            continue
        if p is None:
            continue
        need = p.outcome_refs + p.sec_refs + ([p.ad_limit_ref] if p.ad_limit_ref else [])
        miss = [x for x in need if x not in cited]
        if p.scope_id not in cited:
            miss.append(p.scope_id)
        if miss:
            missing.append(f"{p.ad_id}@{p.scope_id}: {miss}")
    v.add("funded placements cite their evidence", "Evidence", WARN if missing else PASS,
          "; ".join(missing[:4]) if missing else "outcome, secondary, limit and scope records cited for funded pairs")


# --------------------------------------------------------------------------- comparisons
def _served(ds, did):
    d = ds.deliveries[did]
    ad, sc = ds.ads.get(d["ad_id"], {}), ds.scopes.get(d["scope_id"], {})
    return {"copy": _norm(ad.get("ad_copy")), "cta": ad.get("cta"), "media": ad.get("media_path") or "",
            "language": sc.get("language"), "os": sc.get("os"), "region": sc.get("region"),
            "audience": sc.get("audience"), "channel": sc.get("channel")}


def _check_comparisons(v, ds, req, idx, comps, budget, allocs):
    as_of = req["as_of"]
    errs, warns = [], []
    rollout = sum(float(a.get("allocation_usd", 0) or 0) for a in allocs if isinstance(a, dict))
    pricing = rules.test_pricing(req, ds)
    for c in comps:
        st = c.get("status")
        for k in ("arms", "varied", "held_fixed"):
            if not isinstance(c.get(k), list) or not all(isinstance(x, str) for x in c.get(k) or []):
                errs.append(f"{c.get('comparison_id')}: '{k}' must be a list of strings")
        if st == "analyzed":
            cid = c.get("comparison_id")
            rows = ds._ab.get(cid)
            if not rows:
                errs.append(f"unknown comparison_id {cid}")
                continue
            if min(r["reported_on"] for r in rows) > as_of:
                errs.append(f"{cid} reported after the cutoff")
            arms = {r["arm_id"] for r in rows}
            if set(c.get("arms") or []) != arms:
                errs.append(f"{cid} arms {c.get('arms')} != recorded {sorted(arms)}")
            if not c.get("finding"):
                errs.append(f"{cid} has no finding")
            # served difference between the first delivery of each arm
            first = {}
            for r in sorted(rows, key=lambda r: r["delivery_id"]):
                if not r["assignment_method"].lower().startswith("refill"):
                    first.setdefault(r["arm_id"], r["delivery_id"])
            if len(first) == 2:
                a, b = (_served(ds, d) for d in first.values())
                diffs = [k for k in a if a[k] != b[k]]
                if len(diffs) > 1 and len(c.get("varied") or []) <= 1 and c.get("isolates_single_element", None) is not False:
                    warns.append(f"{cid} credits one element but served arms differ in {diffs}")
            text = " ".join({r["changed_element"] for r in rows})
            multi = re.search(r"changed in both|also reports a \w+ difference", text)
            claims_single = c.get("isolates_single_element") is True or re.search(
                r"can be credited to it|isolates? (?:the|a single)", c.get("finding") or "", re.I)
            if multi and claims_single:
                warns.append(f"{cid} credits a single element but the test record reports several changes ('{multi.group(0)}')")
            for ar in c.get("arm_results", []) or []:
                dids = ar.get("delivery_ids") or []
                if not dids:
                    continue
                spend = sum(ds.deliveries[d]["spend_usd"] for d in dids if d in ds.deliveries)
                outs = [ds.outcome(d, req["success_event"], as_of) for d in dids]
                truth = sum(o.value for o in outs) if all(o.status == CONFIRMED for o in outs) else None
                if not _close(ar.get("spend_usd"), spend):
                    errs.append(f"{cid}/{ar.get('arm_id')} spend {ar.get('spend_usd')} != {spend}")
                if ar.get("qualifying_outcomes") != truth:
                    errs.append(f"{cid}/{ar.get('arm_id')} outcomes {ar.get('qualifying_outcomes')} != {truth}")
        elif st == "proposed":
            if c.get("comparison_id") is not None:
                errs.append("proposed comparison must have a null comparison_id")
            if len(c.get("arms") or []) < 2:
                errs.append("proposed comparison needs at least two arms")
            if not c.get("decision_rule"):
                errs.append("proposed comparison lacks a decision_rule")
            if "estimated_cost_usd" in c or pricing:
                est = c.get("estimated_cost_usd")
                if pricing and est is not None:
                    want = pricing["per_arm_usd"] * pricing["arms"] + pricing["fees_usd"]
                    if not _close(est, want):
                        warns.append(f"test cost {est} != {pricing['arms']}x${pricing['per_arm_usd']}+${pricing['fees_usd']} = {want}")
                elif pricing and est is None:
                    warns.append("request gives test prices but the proposal has no estimated_cost_usd")
                avail = c.get("available_for_test_usd")
                if avail is not None and not _close(avail, budget - rollout):
                    errs.append(f"available_for_test_usd {avail} != budget-rollout {budget - rollout:.2f}")
                if c.get("fits_budget") is not None and est is not None and avail is not None:
                    if bool(c["fits_budget"]) != (float(est) <= float(avail) + 1e-9):
                        errs.append("fits_budget inconsistent with cost and available budget")
        else:
            errs.append(f"comparison status {st!r} must be 'analyzed' or 'proposed'")
    # completed comparisons visible for the case that were not reported
    pairs_dids = [d["delivery_id"] for s in ds.case_scopes(req["case_id"]) for d in ds.scope_deliveries(s["scope_id"], as_of)]
    visible = set(ds.comparisons_for(pairs_dids, as_of))
    reported = {c.get("comparison_id") for c in comps if c.get("status") == "analyzed"}
    if visible - reported:
        warns.append(f"completed comparisons not reported: {sorted(visible - reported)}")
    status = FAIL if errs else WARN if warns else PASS
    v.add("comparisons and test designs", "Reasoning", status,
          "; ".join((errs + warns)[:5]) or f"{len(comps)} comparison entries consistent with ab_tests")


# --------------------------------------------------------------------------- creative
def _check_creative(v, ds, idx, recs, as_of):
    errs, infos = [], []
    for r in recs:
        ad = r.get("ad_variant_id")
        if not r.get("element") or not r.get("proposed_change"):
            errs.append(f"{ad}: element and proposed_change are required")
        if ad is not None and ad not in ds.ads:
            errs.append(f"unknown ad {ad}")
            continue
        ref = r.get("reference")
        if not ref or ad is None:
            continue
        ts = _timestamps_ms(ref)
        if ts:
            bounds = [s["segment_end_ms"] for d in ds.ad_deliveries(ad, as_of) for s in ds.segments(d["delivery_id"], as_of)]
            media = ds.ads[ad].get("media_path") or ""
            if not media.endswith(".mp4"):
                errs.append(f"{ad}: timestamp reference but the ad has no video")
            elif bounds and max(ts) > max(bounds) + 50:
                errs.append(f"{ad}: timestamp {ref} beyond video end {max(bounds) / 1000:.2f}s")
            elif not bounds:
                infos.append(f"{ad}: no segment report to bound {ref}")
            continue
        el = (r.get("element") or "").lower()
        if any(k in el for k in ("copy", "sentence", "headline", "caption", "line", "text")):
            if _norm(ref).strip('"') not in _norm(ds.ads[ad].get("ad_copy")):
                errs.append(f"{ad}: quoted copy not found in the served ad copy: {ref[:60]}")
        else:
            infos.append(f"{ad}: visual reference '{ref[:50]}' not machine-verifiable")
        sid = r.get("source_id")
        if sid and sid not in idx.kind and sid != ad:
            errs.append(f"{ad}: source_id {sid} does not exist")
    if errs:
        v.add("creative references", "Reasoning", FAIL, "; ".join(errs[:4]))
    else:
        v.add("creative references", "Reasoning", PASS, f"{len(recs)} recommendation(s) reference real ads/timestamps/copy")
    if infos:
        v.add("creative references (unverifiable)", "Reasoning", INFO, "; ".join(infos[:3]))


# --------------------------------------------------------------------------- trace
def _check_trace(v, req, trace, pairs):
    tools = [e for e in trace if e.get("kind") == "tool_call"]
    names = {e["name"] for e in tools}
    steps = [f"{e['seq']}:{e['name']}" for e in trace if e.get("kind") in ("tool_call", "decision", "llm_call", "validation")]
    v.trace_steps = steps[:12]
    need = {"get_brief", "get_case_scopes", "get_pair_evidence"}
    miss = need - names
    v.add("trace: evidence retrieved", "Evidence", FAIL if miss else PASS,
          f"missing tool calls {sorted(miss)}" if miss else f"{len(tools)} tool calls incl. brief, scopes and per-pair evidence")
    brief = next((e for e in tools if e["name"] == "get_brief"), None)
    if brief is not None and brief.get("summary") != "found":
        v.add("trace: brief found", "Evidence", FAIL, "campaign brief was not retrieved")
    got = {(e["args"]["scope_id"], e["args"]["ad_id"]) for e in tools if e["name"] == "get_pair_evidence"}
    missing = [f"{a}@{s}" for s, a in pairs if (s, a) not in got]
    v.add("trace: all case pairs inspected", "Evidence", WARN if missing else PASS,
          f"not inspected: {missing[:6]}" if missing else f"{len(got)} (scope, ad) pairs inspected")
    bad_args = [e for e in tools if isinstance(e.get("args"), dict) and e["args"].get("as_of") not in (None, req["as_of"])]
    v.add("trace: cutoff passed to tools", "Evidence", FAIL if bad_args else PASS,
          f"{len(bad_args)} tool calls used a different cutoff" if bad_args else f"all dated tool calls used as_of={req['as_of']}")
    errs = [e for e in trace if e.get("kind") == "error"]
    if errs:
        v.add("trace: errors", "Evidence", FAIL, errs[0].get("error", "")[:120])
    if any(e.get("kind") == "validation" and e.get("errors") for e in trace):
        v.add("trace: row validation", "Format", FAIL, "agent's own validation reported errors")
