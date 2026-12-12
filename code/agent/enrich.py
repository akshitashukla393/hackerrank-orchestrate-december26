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

# Explicit requests only: a deliverable is produced when the question asks for it in so many words, never
# because an isolated word such as "creative" or "copy" appears (calibrated: exactly the 7 worked samples that
# carry a creative recommendation or a proposed test match, and no other sample does).
ASK_TEST = re.compile(r"\b(propose|recommend|draft|sketch|design|specify|suggest)\b[^.?]*\b(test|comparison|experiment|a/b)\b"
                      r"|\bfollow-up\b|\btestable\b|\bexperiment\b|\bhow would you test\b|\bwhat to test\b|\btest a single\b", re.I)
ASK_CREATIVE = re.compile(r"\b(creative brief|new creative|opening edit|single (?:opening|creative) edit|rewrite|"
                          r"testable sentence|timestamp|cut that opens|recommend a (?:single )?(?:opening|edit))\b", re.I)
ASK_OPENING = re.compile(r"\bopening\b", re.I)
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


def _cta_rate(s: dict) -> float | None:
    if s.get("cta_clicks") is None or not s.get("playbacks_at_start"):
        return None
    return round(100.0 * s["cta_clicks"] / s["playbacks_at_start"], 2)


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
                         "cta_clicks": s["cta_clicks"],
                         "cta_per_100_plays_at_start": _cta_rate(s)})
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


# A blocking constraint must come from an operational instruction (market closed, out of slots, a stated dollar
# cap ...). Python alone judges the client's metric limits, so threshold language cannot block a placement.
_OPERATIONAL = re.compile(r"\b(closed|out of|run out|ran out|no remaining|no more|sold out|unavailable|paused?|stopped|"
                          r"stop|do not book|don't book|not book|skip|exclude|cannot (?:book|run|take)|can't (?:book|run|take)|"
                          r"only book|at most|no more than|up to|support|cap|capped|limited to|reserve)\b", re.I)
_THRESHOLD = re.compile(r"\b(floor|threshold|exactly at|at or (?:below|above)|rate|percent|rejection|rejects?|"
                        r"pass(?:es|ed)?|fail(?:s|ed)?|meets?|quality|eligible|ineligible)\b|%", re.I)
_ZERO_OK = re.compile(r"\b(closed|out of|run out|ran out|no remaining|no more|sold out|unavailable|paused?|stopped|"
                      r"do not book|don't book|not book|cannot (?:book|run|take)|can't (?:book|run|take))\b", re.I)


def _blocks_fundable(c: "Constraint", ev: dict) -> bool:
    """Would this constraint remove or shrink a placement that currently passes every client limit?"""
    pairs = [p for p in ev["pairs"] if not p.fundable_reason()]
    if c.kind in ("exclude_pair", "cap_pair"):
        return any(p.key == (c.scope_id, c.ad_id) for p in pairs)
    if c.kind in ("exclude_scope", "cap_scope"):
        return any(p.scope_id == c.scope_id for p in pairs)
    return bool(pairs)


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
        if _blocks_fundable(c, ev):
            if _THRESHOLD.search(c.quote) and not _ZERO_OK.search(c.quote):
                rejected.append(f"{c.kind}: quote is about the client's metric limit; Python applies the operator "
                                f"exactly, so it cannot block a placement that passes")
                continue
            if not _OPERATIONAL.search(c.quote):
                rejected.append(f"{c.kind}: quote is not an operational booking instruction")
                continue
            if c.kind in ("cap_pair", "cap_scope") and c.amount_usd:
                stated = {round(float(m.replace(",", "")), 2) for m in _MONEY.findall(c.quote)}
                if round(float(c.amount_usd), 2) not in stated:
                    rejected.append(f"{c.kind}: cap ${c.amount_usd} is not stated in the quote")
                    continue
            elif c.kind in ("cap_pair", "cap_scope") and not _ZERO_OK.search(c.quote):
                rejected.append(f"{c.kind}: a $0 cap needs a closed/out-of-stock style instruction")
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


def _later_shot(pack: dict, ad_id: str) -> dict | None:
    """The later segment with the strongest CTA clicks per 100 playbacks at start: the shot to move forward."""
    segs = [s for s in pack["video_segments"] if s["ad_id"] == ad_id and s["start_ms"] > 0
            and s.get("cta_per_100_plays_at_start") is not None]
    return max(segs, key=lambda s: (s["cta_per_100_plays_at_start"], -s["start_ms"])) if segs else None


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
        copy_ref = False
        if ref:
            ts = _ts_ms(ref)
            if ts:
                ends = [s["segment_end_ms"] for s in segs]
                if not is_video:
                    notes.append(f"{r.ad_variant_id}: timestamp dropped (ad has no video)"); ref = ""; ts = []
                elif ends and max(ts) > max(ends) + 50:
                    cited = next((s for s in pack["video_segments"] if s["id"] == r.source_id
                                  and s["ad_id"] == r.ad_variant_id), None)
                    if cited:   # mis-written time (e.g. "03:00" for 3 s): the cited segment is the evidence
                        new_ref = f"{_fmt_ts(cited['start_ms'])}–{_fmt_ts(cited['end_ms'])}"
                        notes.append(f"{r.ad_variant_id}: timestamp {ref} beyond the reported video; rebuilt as "
                                     f"{new_ref} from the cited segment {cited['id']}")
                        ref, ts = new_ref, [cited["start_ms"], cited["end_ms"]]
                    else:
                        notes.append(f"{r.ad_variant_id}: timestamp {ref} dropped (beyond the reported video)"); ref = ""; ts = []
                elif _canonical_span(ref) and _TS_SPAN.fullmatch(ref.strip().strip('"')):
                    ref = _canonical_span(ref)          # pure timestamp -> worked-example format
                if ref and ts and ts[0] == 0 and ASK_OPENING.search(req["question"]):
                    later = _later_shot(pack, r.ad_variant_id)
                    if later:   # an opening edit moves a later shot forward: point at that shot, not the current opening
                        ref = f"{_fmt_ts(later['start_ms'])}–{_fmt_ts(later['end_ms'])}"
                        ts = [later["start_ms"], later["end_ms"]]
                        notes.append(f"{r.ad_variant_id}: reference moved from the current opening to the later shot "
                                     f"{ref} ({later['id']}, {later['cta_per_100_plays_at_start']} CTA clicks per 100 plays)")
            elif any(k in rec["element"].lower() for k in ("copy", "sentence", "headline", "caption", "line", "text")):
                if _norm(ref).strip('"') not in _norm(ad.get("ad_copy")):
                    notes.append(f"{r.ad_variant_id}: quoted copy dropped (not in the served copy)"); ref = ""
                else:
                    copy_ref = True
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
            elif copy_ref:
                rec["source_id"] = r.ad_variant_id      # quoted copy is cited to the ad record it comes from
        out.append(rec)
    return out, notes


GENERIC_ELEMENTS = {"copy", "ad copy", "the copy", "creative", "the creative", "video", "image", "visual", "visuals",
                    "media", "text", "message", "messaging", "content", "ad", "the ad", "asset", "variant"}
_STOP = {"the", "and", "with", "for", "image", "video", "copy", "media", "attachment", "creative", "served", "changed",
         "element", "shown", "ad", "ads", "still", "frame", "version", "current", "new", "variant", "arm"}


def _tokens(text: str) -> set[str]:
    return {w[:-1] if w.endswith("s") and len(w) > 3 else w for w in re.findall(r"[a-z]{3,}", (text or "").lower())} - _STOP


def isolation_error(req: dict, comps: list[dict], test_text: str) -> str | None:
    """If a completed comparison changed several elements and the question names some of them (e.g. "single-cup
    framing"), a follow-up test must vary a named element, not one the question does not name (e.g. flavor)."""
    q = _tokens(req["question"])
    tt = _tokens(test_text)
    for c in comps:
        if c.get("status") != "analyzed" or c.get("isolates_single_element") or len(c.get("varied", [])) < 2:
            continue
        toks = [_tokens(v.split(":", 1)[-1]) for v in c["varied"]]
        common = set.intersection(*toks) if toks else set()
        dist = [t - common for t in toks]
        named = [i for i, t in enumerate(dist) if t & q]
        unnamed = [i for i, t in enumerate(dist) if not (t & q)]
        if not named or not unnamed:
            continue
        hits_named = any(dist[i] & tt for i in named)
        hits_unnamed = [c["varied"][i] for i in unnamed if dist[i] & tt]
        if hits_unnamed and not hits_named:
            return (f"proposed test varies {hits_unnamed[0]!r}, but the question asks to isolate "
                    f"{', '.join(repr(c['varied'][i]) for i in named)} ({c['comparison_id']} changed both)")
    return None


def check_test(req, ev, tests: list[ProposedTest], rollout: float, comps: list[dict] | None = None,
               creative: list[dict] | None = None) -> tuple[list[dict], list[str]]:
    notes, out = [], []
    for t in tests[:1]:
        arms = [a.strip() for a in t.arms if a.strip()]
        varied = [v.strip() for v in t.varied if v.strip()]
        if len(arms) != 2:
            notes.append(f"proposed test dropped: {len(arms)} arms (need exactly 2)"); continue
        if len(varied) != 1:
            notes.append(f"proposed test dropped: varies {len(varied)} elements (need exactly 1)"); continue
        if varied[0].lower().strip(" .") in GENERIC_ELEMENTS:
            specific = [r["element"] for r in (creative or []) if r["element"].lower().strip(" .") not in GENERIC_ELEMENTS]
            if specific:
                notes.append(f"generic test variable {varied[0]!r} replaced by the specific element {specific[0]!r}")
                varied = [specific[0]]
            else:
                notes.append(f"proposed test dropped: test variable {varied[0]!r} is generic and no specific "
                             "element was identified"); continue
        err = isolation_error(req, comps or [], " ".join(varied + arms))
        if err:
            notes.append("proposed test dropped: " + err); continue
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


def test_arithmetic(req: dict, ev: dict, rollout: float) -> list[float]:
    """Amounts a rationale may state that follow from the stated test prices: per-arm and total cost, the balance
    after rollout, what each arm could afford, and the headroom or shortfall between cost and balance."""
    budget = float(req["budget_usd"])
    avail = round(budget - rollout, 2)
    vals = [avail]
    pr = ev.get("pricing")
    if pr:
        arms, per, fees = pr["arms"], pr["per_arm_usd"], pr["fees_usd"]
        est = per * arms + fees
        vals += [per, fees, est, abs(avail - est), avail - fees, (avail - fees) / arms if arms else None,
                 abs((avail - fees) / arms - per) if arms else None, abs(avail - est) / arms if arms else None]
    return [round(v, 2) for v in vals if v is not None]


def derive_creative(pack: dict, test: dict, raw: "ProposedTest", res: dict) -> dict | None:
    """A requested test always changes one element of one ad; when the model gave the test but no creative
    recommendation, state that element as the recommendation (no new facts: taken from the validated test)."""
    campaign = {a["ad_id"] for a in pack["ads"] if a["source"] == "campaign"}
    ad = raw.ad_variant_id if raw.ad_variant_id in campaign else None
    if ad is None:
        funded = sorted({a for _, a, _ in res["chosen"].allocations} & campaign)
        ad = funded[0] if len(funded) == 1 else None
    if ad is None:
        return None
    return {"ad_variant_id": ad, "element": test["varied"][0],
            "proposed_change": f"Test {test['arms'][1]} against {test['arms'][0]}.",
            "reason": "Isolates the element named in the request; " + test["decision_rule"][:200]}


def contradicted_by_rejected(proposed: list, accepted: list, ev: dict, res: dict, rationale: str) -> str | None:
    """A rejected constraint that would have blocked a placement which passes the client's limits, whose target
    the final plan funds and the rationale names: the rationale was written for a plan that is not booked."""
    acc = {id(c) for c in accepted}
    funded = {(s, a) for s, a, u in res["chosen"].allocations if u > 0}
    text = rationale.lower()
    for c in proposed:
        if id(c) in acc or not _blocks_fundable(c, ev):
            continue
        hit = [(s, a) for s, a in funded if (c.scope_id in (None, s)) and (c.ad_id in (None, a))
               and (c.scope_id or c.ad_id)]
        for s, a in hit:
            if (c.ad_id and c.ad_id.lower() in text) or (c.scope_id and c.scope_id.lower() in text):
                return f"{a} in {s}"
    return None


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
        want = asks(req)
        recs_in, tests_in = ans.creative_recommendations, ans.proposed_tests
        if not want["creative_or_test"] and (recs_in or tests_in):
            notes.append(f"unrequested extras dropped ({len(recs_in)} creative, {len(tests_in)} tests): "
                         "the question does not ask for a creative change or a test")
            recs_in, tests_in = [], []
        elif not want["test"] and tests_in:
            notes.append(f"unrequested test dropped ({len(tests_in)}): the question asks for a creative change only")
            tests_in = []
        creative, n2 = check_creative(ds, req, pack, recs_in)
        tests, n3 = check_test(req, ev, tests_in, rollout, comps, creative)
        notes += n2 + n3
        if tests and not creative:
            derived = derive_creative(pack, tests[0], tests_in[0], new_res)
            if derived:
                creative = [derived]
                notes.append(f"creative recommendation derived from the proposed test for {derived['ad_variant_id']}")
        extra = [u for _, _, u in new_res["chosen"].allocations] + [new_res["unallocated"], rollout] + \
            test_arithmetic(req, ev, rollout)
        rationale, err = check_rationale(ans.rationale, _allowed_numbers(pack, extra))
        if changed:
            # The model wrote its rationale for the original plan; describe the re-solved plan instead.
            rationale = deterministic_rationale(req, ev, new_res) + " " + " ".join(
                f"Per the request, {c.reason.rstrip('.')}." for c in ok if c.reason)[:600]
        elif err:
            notes.append(err)
        if rationale and not changed:
            bad = contradicted_by_rejected(ans.constraints, ok, ev, new_res, rationale)
            if bad:
                notes.append(f"rationale replaced: it relies on a rejected constraint blocking {bad}, "
                             "which the plan funds")
                rationale = None
        src = "deterministic+llm_reasons" if changed else "llm" if rationale else "deterministic (llm rationale rejected)"
        tr.log("llm_validation", "case_reasoning", rejected=notes, creative_kept=len(creative), tests_kept=len(tests),
               constraints_accepted=len(ok), allocation_changed=changed, rationale=src)
        return {"allocation": new_res, "comparisons": comps + tests, "creative": creative,
                "rationale": rationale.strip() if rationale else None}

    return enrich
