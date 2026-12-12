"""Per-case pipeline: retrieve evidence -> compute -> allocate -> (optional LLM) -> validated row."""
from __future__ import annotations

import re
from datetime import date
from typing import Any

from . import rules
from .allocator import allocate
from .data import CONFIRMED, PENDING, Dataset
from .metrics import OUTPUT_STATUS, PairMetrics, case_pairs, meets
from .output import dumps, num, validate_row
from .trace import Tracer

UNIT = {"cost_per_outcome": "USD", "max_confirmed_outcomes": "count", "net_value": "USD"}
# Assignment-text phrases that mean the arms are not a clean randomized comparison.
_INTEGRITY = ("never used", "audience expansion", "replenished", "paced to", "unlinked roster",
              "cannot be joined", "cannot clear", "overlap", "only households that responded",
              "do not share", "legacy crm")


def _fmt_date(s: str) -> str:
    dt = date.fromisoformat(s)
    return f"{dt.strftime('%b')} {dt.day}"


def mmss(ms: int) -> str:
    """Milliseconds from video start as MM:SS (with tenths when not whole)."""
    sec = ms / 1000
    whole = f"{int(sec // 60):02d}:{int(sec % 60):02d}"
    return whole if ms % 1000 == 0 else f"{whole}.{int(ms % 1000 // 100)}"


# ----------------------------------------------------------------------------- evidence
def gather(ds: Dataset, req: dict, tr: Tracer) -> dict[str, Any]:
    cid, as_of = req["case_id"], req["as_of"]
    brief = ds.briefs.get(req["campaign_id"])
    tr.tool("get_brief", {"campaign_id": req["campaign_id"]}, [brief["path"]] if brief else [],
            "found" if brief else "missing")
    scopes = ds.case_scopes(cid)
    tr.tool("get_case_scopes", {"case_id": cid}, [s["scope_id"] for s in scopes],
            [{k: s[k] for k in ("scope_id", "region", "audience", "os", "language", "eligible", "max_spend_usd")}
             for s in scopes])
    uv, uv_ev = rules.unit_values(ds, req)
    spec, spec_ev = rules.build_spec(ds, req)
    tr.log("rules", "deterministic_spec", spec=spec.as_dict(), evidence=uv_ev + spec_ev)
    pairs = case_pairs(ds, req, uv)
    for p in pairs:
        tr.tool("get_pair_evidence", {"scope_id": p.scope_id, "ad_id": p.ad_id, "as_of": as_of},
                p.delivery_ids + p.outcome_refs + p.sec_refs + ([p.ad_limit_ref] if p.ad_limit_ref else []),
                {"spend": p.spend_usd, "outcomes": p.outcomes, "outcome_status": p.outcome_status,
                 "secondary": [p.sec_numerator, p.sec_denominator], "secondary_status": p.sec_status,
                 "meets_limit": p.meets_limit, "ad_limit": p.ad_limit, "fundable": p.fundable_reason(),
                 "hidden_future_records": p.hidden_future, "notes": p.notes})
    dids = [d for p in pairs for d in p.delivery_ids]
    comps = ds.comparisons_for(dids, as_of)
    tr.tool("get_ab_tests", {"delivery_ids": dids, "as_of": as_of}, sorted(comps))
    segs = {d: ds.segments(d, as_of) for d in dids}
    segs = {d: v for d, v in segs.items() if v}
    tr.tool("get_video_segments", {"delivery_ids": dids, "as_of": as_of},
            [s["segment_report_id"] for v in segs.values() for s in v])
    ad_ids = sorted({p.ad_id for p in pairs} | {a["ad_id"] for a in ds.campaign_ads(req["campaign_id"])})
    ads = {a: ds.ads[a] for a in ad_ids if a in ds.ads}
    tr.tool("get_ad_creatives", {"ad_ids": ad_ids}, ad_ids)
    pricing = rules.test_pricing(req, ds)
    if pricing:
        tr.log("rules", "test_pricing", pricing=pricing)
    return {"brief": brief, "scopes": scopes, "pairs": pairs, "spec": spec, "spec_evidence": uv_ev + spec_ev,
            "comparisons": comps, "segments": segs, "ads": ads, "pricing": pricing}


# ----------------------------------------------------------------------------- comparisons
def _arm_metrics(ds: Dataset, req: dict, dids: list[str]) -> dict[str, Any]:
    as_of = req["as_of"]
    spend = sum(ds.deliveries[d]["spend_usd"] for d in dids)
    outs = [ds.outcome(d, req["success_event"], as_of) for d in dids]
    secs = [ds.secondary(d, req["secondary_metric"], as_of) for d in dids]
    o_ok = all(o.status == CONFIRMED for o in outs)
    s_ok = all(s.status == CONFIRMED for s in secs)
    outcomes = sum(o.value for o in outs) if o_ok else None
    num_, den = (sum(s.raw["numerator"] for s in secs), sum(s.raw["denominator"] for s in secs)) if s_ok else (None, None)
    rate = 100.0 * num_ / den if s_ok and den else None
    return {"deliveries": dids, "spend_usd": spend, "outcomes": outcomes,
            "outcome_status": "confirmed" if o_ok else next(o.status for o in outs if o.status != CONFIRMED),
            "cost_per_outcome": spend / outcomes if outcomes else None,
            "sec_numerator": num_, "sec_denominator": den, "sec_rate": rate,
            "sec_status": "confirmed" if s_ok else next(s.status for s in secs if s.status != CONFIRMED),
            "refs": [o.source_id for o in outs if o.source_id] + [s.source_id for s in secs if s.source_id]}


def _held_fixed(text: str) -> list[str]:
    m = re.search(r"(?:Both arms shared|Design controls and observed settings:|^)\s*([^.]*)", text)
    body = m.group(1) if m else text.split(".")[0]
    body = re.sub(r"^Same\s+", "", body)
    parts = [p.strip() for p in re.split(r",\s*(?:and\s+)?|\s+and\s+", body) if p.strip()]
    return parts[:10]


def analyze_comparisons(ds: Dataset, req: dict, ev: dict, tr: Tracer) -> list[dict]:
    out = []
    op, limit = req["secondary_operator"], float(req["secondary_limit_pct"])
    for cid, rows in sorted(ev["comparisons"].items()):
        arms: dict[str, list[dict]] = {}
        for r in rows:
            arms.setdefault(r["arm_id"], []).append(r)
        arm_info = {}
        issues = []
        for arm, rs in sorted(arms.items()):
            main = [r for r in rs if not r["assignment_method"].lower().startswith("refill")]
            excluded = [r["delivery_id"] for r in rs if r not in main]
            if excluded:
                issues.append(f"{arm}: {', '.join(excluded)} recorded separately (refill), not pooled")
            hits = sorted({k for r in rs for k in _INTEGRITY if k in r["assignment_method"].lower()})
            if hits:
                issues.append("assignment integrity concerns (" + ", ".join(hits) + ")")
            if not main:
                issues.append(f"{arm}: no main-panel delivery")
                continue
            m = _arm_metrics(ds, req, [r["delivery_id"] for r in main])
            dl = [ds.deliveries[d] for d in m["deliveries"]]
            m["ad_ids"] = sorted({x["ad_id"] for x in dl})
            m["scope_ids"] = sorted({x["scope_id"] for x in dl})
            m["meets_limit"] = meets(m["sec_rate"], op, limit) if m["sec_status"] == "confirmed" else None
            arm_info[arm] = m
        # What actually differs between the served arms.
        varied, a_ids = [], list(arm_info)
        if len(a_ids) == 2 and all(arm_info[a]["ad_ids"] for a in a_ids):
            A, B = arm_info[a_ids[0]], arm_info[a_ids[1]]
            ad_a, ad_b = ds.ads.get(A["ad_ids"][0], {}), ds.ads.get(B["ad_ids"][0], {})
            if (ad_a.get("ad_copy") or "") != (ad_b.get("ad_copy") or ""):
                varied.append("ad copy")
            if (ad_a.get("cta") or "") != (ad_b.get("cta") or ""):
                varied.append(f"CTA ({ad_a.get('cta') or 'none'} vs {ad_b.get('cta') or 'none'})")
            if (ad_a.get("media_path") or "") != (ad_b.get("media_path") or ""):
                pa, pb = ad_a.get("media_path") or "", ad_b.get("media_path") or ""
                varied.append("media attachment" if pa and pb else "video/image attached versus text only")
            # Same video, different playback window (a different cut was served).
            def _window(m):
                segs = [s for d in m["deliveries"] for s in ds.segments(d, req["as_of"])]
                return (min(s["segment_start_ms"] for s in segs), max(s["segment_end_ms"] for s in segs)) if segs else None
            wa, wb = _window(A), _window(B)
            same_media = (ad_a.get("media_path") or "") == (ad_b.get("media_path") or "") != ""
            if same_media and wa and wb and (abs(wa[0] - wb[0]) > 50 or abs(wa[1] - wb[1]) > 50):
                varied.append(f"video playback window ({mmss(wa[0])}-{mmss(wa[1])} vs {mmss(wb[0])}-{mmss(wb[1])})")
            sa, sb = ds.scopes.get(A["scope_ids"][0], {}), ds.scopes.get(B["scope_ids"][0], {})
            for k in ("region", "language", "os", "audience", "channel", "age_band"):
                if sa.get(k) != sb.get(k):
                    varied.append(f"{k} ({sa.get(k)} vs {sb.get(k)})")
        # The A/B record itself can state that one asset changed in several ways, or that an extra
        # difference (e.g. CTA) was reported at handoff; then no single element can be credited.
        text = " ".join(sorted({r["changed_element"] for r in rows}))
        m = re.search(r"changed in both ([^.]+?) and ([^.]+?)\.", text)
        if m:
            base = varied[0] if varied else "creative"
            varied = [f"{base}: {m.group(1).strip()}", f"{base}: {m.group(2).strip()}"] + varied[1:]
        if re.search(r"also reports a (\w+) difference", text) and not any("CTA" in x for x in varied):
            varied.append("reported " + re.search(r"also reports a (\w+) difference", text).group(1) + " difference")
        if not varied:
            varied = ["no difference found in the served catalog records"]
        isolates = len(varied) == 1
        held = _held_fixed(rows[0]["held_fixed"])
        finding = _finding(req, arm_info, varied, isolates, issues)
        comp = {"status": "analyzed", "comparison_id": cid, "arms": sorted(arm_info), "varied": varied,
                "held_fixed": held, "finding": finding,
                "arm_results": [{"arm_id": a, "ad_ids": m["ad_ids"], "delivery_ids": m["deliveries"],
                                 "spend_usd": num(m["spend_usd"]), "qualifying_outcomes": m["outcomes"],
                                 "primary_value": num(m["cost_per_outcome"]) if req["objective"] == "cost_per_outcome" else m["outcomes"],
                                 "secondary_numerator": m["sec_numerator"], "secondary_denominator": m["sec_denominator"],
                                 "secondary_rate_pct": num(m["sec_rate"]), "secondary_status": OUTPUT_STATUS.get(m["sec_status"], m["sec_status"]),
                                 "meets_limit": m["meets_limit"]} for a, m in sorted(arm_info.items())],
                "isolates_single_element": isolates}
        if issues:
            comp["integrity_issues"] = sorted(set(issues))
        tr.log("analysis", "comparison", comparison=comp, refs=[r for m in arm_info.values() for r in m["refs"]])
        out.append(comp)
    return out


def _finding(req, arms, varied, isolates, issues) -> str:
    parts = []
    for a, m in sorted(arms.items()):
        ad = "/".join(m["ad_ids"])
        if m["outcomes"] is None:
            prim = f"outcomes {m['outcome_status']}"
        else:
            prim = f"${num(m['spend_usd'])} for {m['outcomes']} qualifying outcomes"
            if m["cost_per_outcome"] is not None:
                prim += f" (${num(m['cost_per_outcome'])} each)"
        if m["sec_rate"] is None:
            sec = f"{req['secondary_metric']} {OUTPUT_STATUS.get(m['sec_status'], m['sec_status'])}"
        else:
            verdict = "meets" if m["meets_limit"] else "misses"
            sec = (f"{req['secondary_metric']} {m['sec_numerator']}/{m['sec_denominator']} = {num(m['sec_rate'])}% "
                   f"({verdict} {req['secondary_operator']} {num(float(req['secondary_limit_pct']))}%)")
        parts.append(f"{a} ({ad}): {prim}; {sec}.")
    s = " ".join(parts)
    s += (" Only one served element differs, so the result can be credited to it." if isolates else
          f" The arms differ in {len(varied)} ways ({'; '.join(varied)}), so only the full ads can be compared.")
    if issues:
        s += " Integrity: " + "; ".join(sorted(set(issues))) + "."
    return s


# ----------------------------------------------------------------------------- row assembly
def decision_metrics(req: dict, pairs: list[PairMetrics]) -> list[dict]:
    out = []
    for p in pairs:
        if not p.eligible or p.ad_source != "campaign":
            continue
        out.append({
            "ad_variant_id": p.ad_id, "scope": {"scope_id": p.scope_id},
            "spend_usd": num(p.spend_usd), "qualifying_outcomes": p.outcomes,
            "primary": {"name": req["objective"], "unit": UNIT[req["objective"]],
                        "value": num(p.primary_value), "status": OUTPUT_STATUS[p.primary_status]},
            "secondary": {"name": req["secondary_metric"], "unit": "percent", "value": num(p.sec_value),
                          "numerator": p.sec_numerator, "denominator": p.sec_denominator,
                          "status": OUTPUT_STATUS[p.sec_status], "operator": req["secondary_operator"],
                          "limit": num(float(req["secondary_limit_pct"])), "meets_limit": p.meets_limit},
        })
    return out


def evidence_refs(req: dict, ev: dict, res: dict, comps: list[dict]) -> list[dict]:
    refs = [{"source_id": req["case_id"], "detail": (
        f"Budget ${num(float(req['budget_usd']))}, objective {req['objective']}, {req['secondary_metric']} "
        f"{req['secondary_operator']} {num(float(req['secondary_limit_pct']))}%, evidence cutoff {req['as_of']}.")}]
    if ev["brief"]:
        refs.append({"source_id": req["campaign_id"], "detail": f"Campaign brief {ev['brief']['path']}"})
    funded = {(s, a) for s, a, _ in res["chosen"].allocations}
    for sc in ev["scopes"]:
        cap = sc["max_spend_usd"]
        refs.append({"source_id": sc["scope_id"], "detail":
                     f"{sc['region']} {sc['os'] or ''} {sc['language'] or ''} {sc['audience']}: "
                     + (f"eligible, scope cap ${num(cap)}." if sc["eligible"] and cap is not None else
                        "eligible, no scope cap recorded." if sc["eligible"] else "not eligible for this client.")})
    for p in ev["pairs"]:
        if not p.eligible or p.ad_source != "campaign":
            continue
        region = ev_scope(ev, p.scope_id)
        for r in p.outcome_refs:
            refs.append({"source_id": r, "detail": f"{region} {p.ad_id}: {p.outcomes if p.outcomes is not None else 'no settled'} "
                         f"qualifying outcomes ({p.outcome_status}) on ${num(p.spend_usd)} spend."})
        for r in p.sec_refs:
            refs.append({"source_id": r, "detail": (
                f"{region} {p.ad_id}: {req['secondary_metric']} {p.sec_numerator} of {p.sec_denominator}."
                if p.sec_value is not None else f"{region} {p.ad_id}: {req['secondary_metric']} {p.sec_status}.")})
        if p.ad_limit_ref:
            refs.append({"source_id": p.ad_limit_ref, "detail": f"{p.ad_id} in {region} limited to ${num(p.ad_limit)}: {p.ad_limit_reason[:160]}"})
        if p.key in funded:
            for d in p.delivery_ids:
                refs.append({"source_id": d, "detail": f"{p.ad_id} ran in {region}; ${num(p.spend_usd)} spent, "
                             f"{p.impressions:,} impressions, {p.clicks:,} clicks."})
    for c in comps:
        if c["status"] == "analyzed":
            refs.append({"source_id": c["comparison_id"], "detail": f"Completed comparison of {', '.join(c['arms'])}; varied: {'; '.join(c['varied'])}."})
    seen, out = set(), []
    for r in refs:
        if r["source_id"] not in seen:
            seen.add(r["source_id"]); out.append(r)
    return out


def ev_scope(ev: dict, scope_id: str) -> str:
    for s in ev["scopes"]:
        if s["scope_id"] == scope_id:
            return s["region"] or scope_id
    return scope_id


def deterministic_rationale(req: dict, ev: dict, res: dict) -> str:
    alloc = res["chosen"].allocations
    by = {p.key: p for p in ev["pairs"]}
    if not alloc:
        reasons = sorted(set(res["blocked"].values())) or ["no eligible delivery evidence"]
        return (f"No placement qualifies at the {req['as_of']} cutoff ({'; '.join(reasons[:3])}), so the full "
                f"${num(float(req['budget_usd']))} stays unallocated.")
    bits = []
    for s, a, u in alloc:
        p = by[(s, a)]
        bits.append(f"${num(u)} to {a} in {ev_scope(ev, s)} ({req['objective']} {num(p.primary_value)}, "
                    f"{req['secondary_metric']} {num(p.sec_value)}% {req['secondary_operator']} {num(float(req['secondary_limit_pct']))}%)")
    txt = "Fund " + "; ".join(bits) + "."
    if res["unallocated"] > 0:
        txt += f" ${num(res['unallocated'])} stays unallocated because remaining qualifying placements are capped or blocked."
    return txt


def build_row(ds: Dataset, req: dict, tr: Tracer, llm_enricher=None) -> dict[str, str]:
    tr.log("input", "request", request=req)
    ev = gather(ds, req, tr)
    budget = float(req["budget_usd"])
    res = allocate(ev["pairs"], budget, ev["spec"])
    tr.log("decision", "allocation", strategies=res["strategies"], candidates=res["candidates"],
           blocked=res["blocked"], chosen=res["chosen"].strategy, unallocated=res["unallocated"],
           optimality=res["optimality_claim"])
    comps = analyze_comparisons(ds, req, ev, tr)
    det = _assemble(req, ev, res, comps, [], deterministic_rationale(req, ev, res))
    errs = validate_row(det, budget)
    if errs:
        tr.log("validation", "row", errors=errs)
        raise ValueError(f"{req['case_id']}: invalid deterministic row: {errs}")
    row, source = det, "deterministic"
    if llm_enricher is not None:
        try:
            enriched = llm_enricher(ds, req, ev, res, comps, tr)
        except Exception as e:  # noqa: BLE001 - enrichment can never break a case
            tr.log("llm", "enricher_exception", error=repr(e)[:300])
            enriched = None
        if enriched:
            cand = _assemble(req, ev, enriched.get("allocation", res), enriched.get("comparisons", comps),
                             enriched.get("creative") or [], enriched.get("rationale") or det["rationale"])
            cerrs = validate_row(cand, budget)
            if cerrs:
                tr.log("validation", "llm_row_rejected", errors=cerrs)
            else:
                row, source = cand, "llm_enriched"
    tr.log("validation", "row", errors=[], source=source)
    tr.log("output", "row", row=row)
    return row


def _assemble(req: dict, ev: dict, res: dict, comps: list[dict], creative: list[dict], rationale: str) -> dict[str, str]:
    allocations = [{"ad_variant_id": a, "scope": {"scope_id": s}, "allocation_usd": num(u)}
                   for s, a, u in res["chosen"].allocations]
    return {
        "case_id": req["case_id"],
        "allocations_json": dumps(allocations),
        "unallocated_budget_usd": str(num(res["unallocated"])),
        "decision_metrics_json": dumps(decision_metrics(req, ev["pairs"])),
        "creative_recommendations_json": dumps(creative),
        "comparisons_json": dumps([{k: v for k, v in c.items()} for c in comps]),
        "evidence_refs_json": dumps(evidence_refs(req, ev, res, comps)),
        "rationale": " ".join(str(rationale).split()),
    }
