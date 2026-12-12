"""LLM enrichment: compact evidence pack -> model JSON -> deterministic validation -> row fields.

The model may only (a) tighten the allocation with constraints it can quote from the question or an in-force
limit text, (b) propose creative changes and one A/B test, and (c) write the rationale. Python validates every
item, recomputes the allocation and all test arithmetic itself, and falls back to deterministic output for any
field that fails. Nothing the model returns reaches output.csv without passing these checks.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from . import media
from .allocator import allocate
from .llm.base import Part, ProviderError
from .metrics import OUTPUT_STATUS
from .output import num

PROMPT_FILES = ("system.md", "case.md")

ASK_TEST = re.compile(r"\b(propose|recommend|draft|sketch|design|specify|suggest|plan)\b[^.?]*\b(test|comparison|experiment|a/b)\b"
                      r"|\bfollow-up\b|\btestable\b|\bexperiment\b|\bhow would you test\b|\bwhat to test\b|\btest a single\b", re.I)
ASK_CREATIVE = re.compile(r"\b(creative|rewrite|edit|timestamp|opening|copy line|headline|caption|sentence|still|frame|"
                          r"thumbnail|cut|scene|shot)\b", re.I)
ASK_INTERPRET = re.compile(r"\b(unless|except|only|first|before|after|priority|prefer|closed|pause|hold|skip|exclude|"
                           r"without|instead|cannot|can't|don't|do not|no more than|at most|explain|why|which)\b", re.I)


# ----------------------------------------------------------------------------- response schema
class Constraint(BaseModel):
    model_config = ConfigDict(extra="ignore")
    kind: str
    scope_id: str | None = None
    ad_id: str | None = None
    amount_usd: float | None = None
    quote: str = ""
    reason: str = ""


class CreativeRec(BaseModel):
    model_config = ConfigDict(extra="ignore")
    ad_variant_id: str
    element: str = Field(min_length=1, max_length=120)
    proposed_change: str = Field(min_length=1, max_length=400)
    reference: str | None = Field(default=None, max_length=300)
    reason: str | None = Field(default=None, max_length=400)
    source_id: str | None = None


class ProposedTest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    arms: list[str]
    varied: list[str]
    held_fixed: list[str] = []
    decision_rule: str = Field(min_length=1, max_length=500)
    ad_variant_id: str | None = None


class CaseAnswer(BaseModel):
    model_config = ConfigDict(extra="ignore")
    constraints: list[Constraint] = []
    creative_recommendations: list[CreativeRec] = []
    proposed_tests: list[ProposedTest] = []
    rationale: str = Field(min_length=1, max_length=1500)


_STR = {"type": "string"}
RESPONSE_SCHEMA: dict = {
    "type": "object",
    "properties": {
        "constraints": {"type": "array", "items": {"type": "object", "properties": {
            "kind": {"type": "string", "enum": ["exclude_pair", "exclude_scope", "cap_pair", "cap_scope", "max_funded_pairs"]},
            "scope_id": _STR, "ad_id": _STR, "amount_usd": {"type": "number"}, "quote": _STR, "reason": _STR},
            "required": ["kind", "quote", "reason"]}},
        "creative_recommendations": {"type": "array", "items": {"type": "object", "properties": {
            "ad_variant_id": _STR, "element": _STR, "reference": _STR, "proposed_change": _STR, "reason": _STR,
            "source_id": _STR}, "required": ["ad_variant_id", "element", "proposed_change"]}},
        "proposed_tests": {"type": "array", "items": {"type": "object", "properties": {
            "arms": {"type": "array", "items": _STR}, "varied": {"type": "array", "items": _STR},
            "held_fixed": {"type": "array", "items": _STR}, "decision_rule": _STR, "ad_variant_id": _STR},
            "required": ["arms", "varied", "held_fixed", "decision_rule"]}},
        "rationale": _STR,
    },
    "required": ["constraints", "creative_recommendations", "proposed_tests", "rationale"],
}


def prompt_version(prompts_dir: Path) -> str:
    h = hashlib.sha256()
    for name in PROMPT_FILES:
        p = Path(prompts_dir) / name
        h.update(name.encode() + b"\0" + (p.read_bytes() if p.exists() else b""))
    h.update(json.dumps(RESPONSE_SCHEMA, sort_keys=True).encode())
    return h.hexdigest()[:12]


# ----------------------------------------------------------------------------- selection
def asks(req: dict) -> dict:
    q = req["question"]
    t, c = bool(ASK_TEST.search(q)), bool(ASK_CREATIVE.search(q))
    return {"test": t, "creative": c, "creative_or_test": t or c, "interpret": bool(ASK_INTERPRET.search(q)),
            "visual": media.wants_vision(q)}


SCOPES = ("all", "deliverables")


def needs_llm(req: dict, comps: list[dict], scope: str = "all") -> tuple[bool, str]:
    """Skip the model when the deterministic row already answers everything the question asks.
    scope="deliverables" calls the model only for creative/test/visual/comparison questions (saves quota)."""
    a = asks(req)
    if a["creative_or_test"]:
        return True, "question asks for a creative change or a test"
    if a["visual"]:
        return True, "question is about what an ad shows"
    if comps:
        return True, "completed comparisons need interpretation"
    if a["interpret"] and scope == "all":
        return True, "question carries conditions or asks for an explanation"
    return False, "deterministic plan answers the question"


def priority(req: dict) -> int:
    """Lower runs first, so a quota stop leaves only the least valuable cases on deterministic output."""
    a = asks(req)
    return 0 if a["creative_or_test"] else 1 if a["visual"] else 2 if a["interpret"] else 3


# ----------------------------------------------------------------------------- evidence pack
def _short(s: str | None, n: int) -> str | None:
    if s is None:
        return None
    s = " ".join(str(s).split())
    return s if len(s) <= n else s[: n - 1] + "…"


def build_pack(ds, req: dict, ev: dict, res: dict, comps: list[dict]) -> dict:
    pairs = []
    for p in ev["pairs"]:
        if p.ad_source != "campaign":
            continue
        pairs.append({
            "ad_id": p.ad_id, "scope_id": p.scope_id, "eligible": bool(p.eligible), "scope_cap": num(p.scope_cap),
            "spend_usd": num(p.spend_usd), "outcomes": p.outcomes, "outcome_status": OUTPUT_STATUS.get(p.outcome_status, p.outcome_status),
            "primary": num(p.primary_value), "secondary_pct": num(p.sec_value),
            "secondary_status": OUTPUT_STATUS.get(p.sec_status, p.sec_status), "meets_limit": p.meets_limit,
            "ad_limit_usd": num(p.ad_limit), "ad_limit_id": p.ad_limit_ref, "ad_limit_text": _short(p.ad_limit_reason, 260),
            "fundable": p.fundable_reason() or "yes"})
    ad_ids = sorted({p["ad_id"] for p in pairs} | {a for c in comps for ar in c.get("arm_results", []) for a in ar["ad_ids"]})
    ads = []
    for a in ad_ids:
        ad = ds.ads.get(a)
        if not ad:
            continue
        mp = ad.get("media_path") or ""
        ads.append({"ad_id": a, "source": ad.get("ad_source"), "copy": _short(ad.get("ad_copy"), 300),
                    "cta": ad.get("cta"), "media": "video" if mp.endswith(".mp4") else "image" if mp else "none"})
    segs = []
    for did, rows in sorted(ev["segments"].items()):
        ad_id = ds.deliveries[did]["ad_id"]
        for s in rows:
            segs.append({"id": s["segment_report_id"], "ad_id": ad_id, "delivery_id": did,
                         "start_ms": s["segment_start_ms"], "end_ms": s["segment_end_ms"],
                         "plays_start": s["playbacks_at_start"], "plays_end": s["playbacks_at_end"],
                         "cta_clicks": s["cta_clicks"]})
    comp_view = [{"comparison_id": c["comparison_id"], "arms": c["arms"], "varied": c["varied"],
                  "isolates_single_element": c["isolates_single_element"], "finding": _short(c["finding"], 500),
                  "integrity_issues": c.get("integrity_issues", [])} for c in comps if c["status"] == "analyzed"]
    plan = [{"ad_id": a, "scope_id": s, "usd": num(u)} for s, a, u in res["chosen"].allocations]
    brief = ev["brief"]["text"] if ev.get("brief") and "text" in ev["brief"] else None
    return {
        "request": {k: req[k] for k in ("case_id", "as_of", "question", "budget_usd", "objective", "success_event",
                                        "secondary_metric", "secondary_operator", "secondary_limit_pct") if k in req},
        "brief": _short(brief, 1200),
        "scopes": [{"scope_id": s["scope_id"], "region": s["region"], "os": s.get("os"), "language": s.get("language"),
                    "audience": s.get("audience"), "eligible": bool(s["eligible"]), "cap_usd": num(s["max_spend_usd"])}
                   for s in ev["scopes"]],
        "pairs": pairs, "ads": ads, "comparisons": comp_view, "video_segments": segs[:24],
        "test_pricing": ev.get("pricing"),
        "deterministic_plan": {"allocations": plan, "unallocated_usd": num(res["unallocated"]),
                               "blocked": dict(list(res["blocked"].items())[:12])},
        "asks": asks(req),
    }


def render(prompts_dir: Path, pack: dict) -> tuple[str, str]:
    system = (Path(prompts_dir) / "system.md").read_text(encoding="utf-8")
    head = (Path(prompts_dir) / "case.md").read_text(encoding="utf-8").format(
        case_id=pack["request"]["case_id"], as_of=pack["request"]["as_of"])
    return system, head + "\n" + json.dumps(pack, ensure_ascii=False, separators=(",", ":"))


# ----------------------------------------------------------------------------- validation
_TS = re.compile(r"(\d{1,2}):(\d{2})(?:\.(\d))?")
_TS_SPAN = re.compile(r"(\d{1,2}:\d{2}(?:\.\d)?)(?:\s*(?:-|–|—|to)\s*(\d{1,2}:\d{2}(?:\.\d)?))?")


def _fmt_ts(ms: int) -> str:
    sec, tenth = divmod(ms, 1000)
    out = f"{sec // 60:02d}:{sec % 60:02d}"
    return out + (f".{tenth // 100}" if tenth else "")


def _canonical_span(text: str) -> str | None:
    """First MM:SS or MM:SS–MM:SS in ``text`` in the worked-example format ("00:03–00:04"), else None."""
    m = _TS_SPAN.search(text or "")
    if not m:
        return None
    parts = [_fmt_ts(_ts_ms(x)[0]) for x in m.groups() if x]
    return "–".join(parts)
_MONEY = re.compile(r"\$\s?(\d[\d,]*(?:\.\d+)?)")


def _norm(s: str | None) -> str:
    return " ".join((s or "").replace("’", "'").replace("“", '"').replace("”", '"').lower().split())


def _ts_ms(ref: str) -> list[int]:
    return [(int(m) * 60 + int(s)) * 1000 + int(t or 0) * 100 for m, s, t in _TS.findall(ref or "")]


def _allowed_numbers(pack: dict, extra: list[float]) -> set[float]:
    text = json.dumps(pack, ensure_ascii=False)
    vals = {round(float(x.replace(",", "")), 2) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}
    return vals | {round(float(x), 2) for x in extra if x is not None}


def check_constraints(ds, req, ev, items: list[Constraint]) -> tuple[list[Constraint], list[str]]:
    texts = [req["question"]] + [p.ad_limit_reason for p in ev["pairs"] if p.ad_limit_reason]
    scopes = {s["scope_id"]: s for s in ev["scopes"]}
    pairs = {p.key: p for p in ev["pairs"]}
    ok, rejected = [], []
    for c in items:
        q = _norm(c.quote)
        if len(q) < 6 or not any(q in _norm(t) for t in texts):
            rejected.append(f"{c.kind}: quote not found verbatim in the question or an in-force limit text")
            continue
        if c.kind in ("exclude_pair", "cap_pair"):
            if (c.scope_id, c.ad_id) not in pairs:
                rejected.append(f"{c.kind}: unknown placement {c.scope_id}/{c.ad_id}")
                continue
        elif c.kind in ("exclude_scope", "cap_scope"):
            if c.scope_id not in scopes:
                rejected.append(f"{c.kind}: scope {c.scope_id} is not in this case")
                continue
        elif c.kind != "max_funded_pairs":
            rejected.append(f"unknown constraint kind {c.kind}")
            continue
        if c.kind in ("cap_pair", "cap_scope", "max_funded_pairs") and (c.amount_usd is None or c.amount_usd < 0):
            rejected.append(f"{c.kind}: needs a non-negative amount")
            continue
        if c.kind.endswith(("pair", "scope")) and c.kind != "max_funded_pairs":
            sc = scopes.get(c.scope_id, {})
            mentions = {str(c.ad_id or ""), str(c.scope_id or "")} | {str(sc.get(k) or "") for k in ("region", "language", "os", "audience")}
            limit_text = _norm(pairs[(c.scope_id, c.ad_id)].ad_limit_reason) if (c.scope_id, c.ad_id) in pairs else ""
            if not any(m and _norm(m) in q for m in mentions) and not (limit_text and q in limit_text):
                rejected.append(f"{c.kind}: quote does not name the targeted ad or market")
                continue
        ok.append(c)
    return ok, rejected


def apply_constraints(spec, items: list[Constraint]):
    spec = copy.deepcopy(spec)
    for c in items:
        if c.kind == "exclude_pair":
            spec.exclude_pairs.add((c.scope_id, c.ad_id))
        elif c.kind == "exclude_scope":
            spec.exclude_scopes.add(c.scope_id)
        elif c.kind == "cap_pair":
            k = (c.scope_id, c.ad_id)
            spec.extra_pair_caps[k] = min(spec.extra_pair_caps.get(k, float("inf")), float(c.amount_usd))
        elif c.kind == "cap_scope":
            spec.extra_scope_caps[c.scope_id] = min(spec.extra_scope_caps.get(c.scope_id, float("inf")), float(c.amount_usd))
        elif c.kind == "max_funded_pairs":
            n = int(c.amount_usd)
            spec.max_funded_pairs = n if spec.max_funded_pairs is None else min(spec.max_funded_pairs, n)
        spec.notes.append(f"llm:{c.kind}: {c.quote[:120]}")
    return spec


def check_creative(ds, req, pack, recs: list[CreativeRec]) -> tuple[list[dict], list[str]]:
    allowed_ads = {a["ad_id"] for a in pack["ads"] if a["source"] == "campaign"}
    seg_ids = {s["id"] for s in pack["video_segments"]}
    out, notes = [], []
    for r in recs[:3]:
        if r.ad_variant_id not in allowed_ads:
            notes.append(f"creative for {r.ad_variant_id} dropped: not a campaign ad in this case")
            continue
        ad = ds.ads[r.ad_variant_id]
        rec: dict[str, Any] = {"ad_variant_id": r.ad_variant_id, "element": r.element.strip()}
        ref = (r.reference or "").strip()
        is_video = (ad.get("media_path") or "").endswith(".mp4")
        if not ref and is_video and _canonical_span(r.proposed_change):
            # The model put the requested timestamp inside the change text: the contract wants it in `reference`.
            ref = _canonical_span(r.proposed_change)
            notes.append(f"{r.ad_variant_id}: timestamp moved from proposed_change to reference ({ref})")
        segs = [s for d in ds.ad_deliveries(r.ad_variant_id, req["as_of"]) for s in ds.segments(d["delivery_id"], req["as_of"])]
        ts: list[int] = []
        if ref:
            ts = _ts_ms(ref)
            if ts:
                ends = [s["segment_end_ms"] for s in segs]
                if not is_video:
                    notes.append(f"{r.ad_variant_id}: timestamp dropped (ad has no video)"); ref = ""; ts = []
                elif ends and max(ts) > max(ends) + 50:
                    notes.append(f"{r.ad_variant_id}: timestamp {ref} dropped (beyond the reported video)"); ref = ""; ts = []
                elif _canonical_span(ref) and _TS_SPAN.fullmatch(ref.strip().strip('"')):
                    ref = _canonical_span(ref)          # pure timestamp -> worked-example format
            elif any(k in rec["element"].lower() for k in ("copy", "sentence", "headline", "caption", "line", "text")):
                if _norm(ref).strip('"') not in _norm(ad.get("ad_copy")):
                    notes.append(f"{r.ad_variant_id}: quoted copy dropped (not in the served copy)"); ref = ""
        if ref:
            rec["reference"] = ref
        rec["proposed_change"] = r.proposed_change.strip()
        if r.reason:
            rec["reason"] = r.reason.strip()
        covering = [s["segment_report_id"] for s in segs if s["segment_report_id"] in seg_ids
                    and ts and s["segment_start_ms"] <= ts[0] < s["segment_end_ms"]]
        if r.source_id and r.source_id in seg_ids and (not ts or r.source_id in covering or not covering):
            rec["source_id"] = r.source_id
        else:
            if r.source_id:
                notes.append(f"{r.ad_variant_id}: source_id {r.source_id} dropped (not the case segment for this reference)")
            if covering:
                rec["source_id"] = covering[0]          # cite the reported segment that contains the reference
        out.append(rec)
    return out, notes


def check_test(req, ev, tests: list[ProposedTest], rollout: float) -> tuple[list[dict], list[str]]:
    notes, out = [], []
    for t in tests[:1]:
        arms = [a.strip() for a in t.arms if a.strip()]
        varied = [v.strip() for v in t.varied if v.strip()]
        if len(arms) != 2:
            notes.append(f"proposed test dropped: {len(arms)} arms (need exactly 2)"); continue
        if len(varied) != 1:
            notes.append(f"proposed test dropped: varies {len(varied)} elements (need exactly 1)"); continue
        c: dict[str, Any] = {"status": "proposed", "comparison_id": None, "arms": arms, "varied": varied,
                             "held_fixed": [h.strip() for h in t.held_fixed if h.strip()][:10],
                             "decision_rule": " ".join(t.decision_rule.split())}
        pr = ev.get("pricing")
        if pr:
            est = pr["per_arm_usd"] * pr["arms"] + pr["fees_usd"]
            avail = round(float(req["budget_usd"]) - rollout, 2)
            c.update({"estimated_cost_usd": num(est), "available_for_test_usd": num(avail), "fits_budget": est <= avail + 1e-9})
        out.append(c)
    return out, notes


def check_rationale(text: str, allowed: set[float]) -> tuple[str | None, str | None]:
    t = " ".join((text or "").split())
    if not t:
        return None, "empty rationale"
    for m in _MONEY.findall(t):
        v = round(float(m.replace(",", "")), 2)
        if v not in allowed:
            return None, f"rationale mentions ${m}, which is not in the evidence or the plan"
    return t, None


# ----------------------------------------------------------------------------- enricher
def make_enricher(llm, prompts_dir: Path, dataset_root: Path, media_cache: Path | None = None,
                  scope: str = "all"):
    """Return the ``llm_enricher`` hook for planner.build_row (None when the provider is 'none')."""
    if llm is None or not llm.enabled:
        return None
    from .planner import deterministic_rationale

    def enrich(ds, req, ev, res, comps, tr):
        need, why = needs_llm(req, comps, scope)
        tr.log("llm", "selection", needed=need, reason=why, scope=scope)
        if not need:
            return None
        pack = build_pack(ds, req, ev, res, comps)
        system, text = render(prompts_dir, pack)
        parts = [Part.t(text)]
        assets = media.select_assets(ds, req, ev, res, comps)
        for a in assets:
            imgs, err = media.load_asset_images(dataset_root, a, media_cache)
            tr.log("llm", "visual_asset", ad_id=a.ad_id, path=a.path, media_kind=a.kind, reason=a.reason,
                   frames=[lbl for lbl, _ in imgs], skipped=err)
            for lbl, data in imgs:
                parts.append(Part.t(f"[{lbl}]"))
                parts.append(Part("image", data=data, mime="image/jpeg", label=lbl, reason=a.reason))
        try:
            r = llm.call(case_id=req["case_id"], purpose="case_reasoning", system=system, parts=parts,
                         schema=RESPONSE_SCHEMA)
            ans = CaseAnswer.model_validate(r.data)
        except ValidationError as e:
            tr.log("llm_call", "case_reasoning", status="schema_invalid", errors=str(e)[:500])
            try:
                r = llm.call(case_id=req["case_id"], purpose="case_reasoning_repair", system=system, schema=RESPONSE_SCHEMA,
                             parts=parts + [Part.t("Your previous JSON did not match the schema: " + str(e)[:300]
                                                   + ". Reply again with one valid JSON object.")])
                ans = CaseAnswer.model_validate(r.data)
            except (ProviderError, ValidationError) as e2:
                tr.log("llm_call", "case_reasoning_repair", status="fallback", error=str(e2)[:300])
                return None
        except ProviderError as e:
            tr.log("llm_call", "case_reasoning", status="fallback", error_kind=e.kind, error=e.message[:300])
            return None
        tr.log("llm_call", "case_reasoning", status="cached" if r.cached else "ok", model=r.model_id,
               input_tokens=r.input_tokens, output_tokens=r.output_tokens, thinking_tokens=r.thinking_tokens,
               attempts=r.attempts, images=sum(1 for p in parts if p.kind == "image"), response=r.data)

        notes: list[str] = []
        # 1. constraints: verbatim-quoted, tightening only, then re-solve in Python.
        ok, rej = check_constraints(ds, req, ev, ans.constraints)
        notes += rej
        new_res, changed = res, False
        if ok:
            spec = apply_constraints(ev["spec"], ok)
            cand = allocate(ev["pairs"], float(req["budget_usd"]), spec)
            changed = cand["chosen"].allocations != res["chosen"].allocations
            new_res = cand
            tr.log("decision", "allocation_after_llm_constraints", accepted=[c.model_dump() for c in ok],
                   changed=changed, chosen=cand["chosen"].strategy, allocations=cand["chosen"].allocations,
                   unallocated=cand["unallocated"], optimality=cand["optimality_claim"])
        rollout = sum(u for _, _, u in new_res["chosen"].allocations)
        creative, n2 = check_creative(ds, req, pack, ans.creative_recommendations)
        tests, n3 = check_test(req, ev, ans.proposed_tests, rollout)
        notes += n2 + n3
        extra = [u for _, _, u in new_res["chosen"].allocations] + [new_res["unallocated"], rollout] + \
                [v for t in tests for v in (t.get("estimated_cost_usd"), t.get("available_for_test_usd"))]
        rationale, err = check_rationale(ans.rationale, _allowed_numbers(pack, extra))
        if changed:
            # The model wrote its rationale for the original plan; describe the re-solved plan instead.
            rationale = deterministic_rationale(req, ev, new_res) + " " + " ".join(
                f"Per the request, {c.reason.rstrip('.')}." for c in ok if c.reason)[:600]
        elif err:
            notes.append(err)
        src = "deterministic+llm_reasons" if changed else "llm" if rationale else "deterministic (llm rationale rejected)"
        tr.log("llm_validation", "case_reasoning", rejected=notes, creative_kept=len(creative), tests_kept=len(tests),
               constraints_accepted=len(ok), allocation_changed=changed, rationale=src)
        return {"allocation": new_res, "comparisons": comps + tests, "creative": creative,
                "rationale": rationale.strip() if rationale else None}

    return enrich
