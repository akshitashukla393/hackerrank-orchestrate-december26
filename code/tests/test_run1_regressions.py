"""Regression tests for the six problems found in the first live 37-sample Gemini run.

1. creative/test produced for questions that did not ask for them (13 cases)
2. case_32 test varied the flavor instead of the cup framing the question names
3. generic test variables such as ["copy"]
4. correct test arithmetic in the rationale ($10 to spare, $20 shortfall) rejected as invented
5. a model constraint re-judging the quality floor (result exactly at the limit) as a rejection
6. creative references pointing at the current opening instead of the later shot being moved forward

All model answers are replayed through the fake provider; nothing here touches the network.
"""
from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path

import pytest

from agent.data import Dataset
from agent.enrich import asks, make_enricher, prompt_version
from agent.llm import LLM
from agent.llm.control import ResponseCache
from agent.llm.providers import FakeProvider
from agent.planner import build_row
from agent.trace import Tracer
from conftest import request
from evaluation.checks import FAIL, SourceIndex, check_case

ROOT = Path(__file__).resolve().parents[2]
PROMPTS = ROOT / "code" / "prompts"


@pytest.fixture(scope="module")
def real():
    ds = Dataset(ROOT / "dataset")
    reqs = {r["case_id"]: r for r in ds.load_requests(ROOT / "dataset" / "sample_marketing_requests.csv")}
    return ds, SourceIndex(ds), reqs


@pytest.fixture(autouse=True)
def _no_env(monkeypatch):
    for k in ("LLM_PROVIDER", "GEMINI_MAX_CALLS", "GEMINI_DAILY_LIMIT"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr("agent.llm.client.load_dotenv", lambda *a, **k: None)


def _llm(provider, tmp_path, version="test"):
    return LLM(provider, prompt_version=version, cache=ResponseCache(tmp_path / "cache"))


def _run(ds, req, answer, tmp_path):
    fake = FakeProvider(script=[answer])
    tr = Tracer(req["case_id"], "test")
    row = build_row(ds, req, tr, make_enricher(_llm(fake, tmp_path), PROMPTS, ROOT / "dataset", None))
    return row, tr.events, fake


def _det(ds, req):
    return build_row(ds, req, Tracer(req["case_id"], "det"))


def _validation(events):
    return next(e for e in events if e.get("kind") == "llm_validation")


def _answer(**kw):
    base = {"constraints": [], "creative_recommendations": [], "proposed_tests": [], "rationale": "Keep the plan."}
    base.update(kw)
    return base


def _no_fail(ds, idx, req, row, events):
    return not [c for c in check_case(ds, idx, req, row, events).checks if c.status == FAIL]


def _proposed(row):
    return [c for c in json.loads(row["comparisons_json"]) if c["status"] == "proposed"]


EXTRA_CREATIVE = {"ad_variant_id": "ad_13", "element": "video opening", "proposed_change": "Open on the app."}
EXTRA_TEST = {"arms": ["Current ad", "New opening"], "varied": ["opening shot"], "held_fixed": ["copy"],
              "decision_rule": "Switch if cost per outcome falls and the secondary limit holds."}


# ----------------------------------------------------------------------------- 1. request matching
def test_ask_detection_matches_exactly_the_gold_cases_with_creative_or_tests(real):
    _, _, reqs = real
    gold = {r["case_id"]: r for r in csv.DictReader(open(ROOT / "dataset" / "sample_output.csv", encoding="utf-8"))}
    want_creative = {c for c, r in gold.items() if json.loads(r["creative_recommendations_json"])}
    want_test = {c for c, r in gold.items() if any(x.get("status") == "proposed" for x in json.loads(r["comparisons_json"]))}
    assert {c for c, r in reqs.items() if asks(r)["creative_or_test"]} == want_creative | want_test
    assert {c for c, r in reqs.items() if asks(r)["test"]} == want_test


@pytest.mark.parametrize("q", [
    "Which creative performed best in Boston?",                    # isolated word "creative"
    "Fund the ad whose copy mentions pickup.",                     # isolated word "copy"
    "Compare the video and the still, then allocate the budget.",
    "Explain why the test result does not change the plan.",       # mentions a test, asks for none
])
def test_isolated_words_are_not_requests(q):
    a = asks(request(question=q))
    assert not a["creative_or_test"] and not a["test"]


@pytest.mark.parametrize("q", [
    "Propose a two-arm test of the opening.",
    "Recommend a single opening edit and give its timestamp.",
    "Draft a controlled test of the sentence about verification.",
    "Specify a follow-up that can isolate the framing claim.",
])
def test_explicit_requests_are_detected(q):
    assert asks(request(question=q))["creative_or_test"]


RUN1_OVERPRODUCED = ["case_03", "case_04", "case_05", "case_08", "case_09", "case_10", "case_15", "case_17",
                     "case_19", "case_20", "case_24", "case_28", "case_31"]


@pytest.mark.parametrize("cid", RUN1_OVERPRODUCED)
def test_unrequested_creative_and_tests_are_dropped(real, tmp_path, cid):
    ds, idx, reqs = real
    req = reqs[cid]
    assert not asks(req)["creative_or_test"]
    row, events, fake = _run(ds, req, _answer(creative_recommendations=[EXTRA_CREATIVE], proposed_tests=[EXTRA_TEST]),
                             tmp_path)
    if not fake.calls:          # no model call needed for this case at all: nothing to drop
        assert row == _det(ds, req)
        return
    assert json.loads(row["creative_recommendations_json"]) == [] and _proposed(row) == []
    assert any("unrequested extras dropped" in n for n in _validation(events)["rejected"])
    assert _no_fail(ds, idx, req, row, events)


def test_creative_only_request_drops_a_test(real, tmp_path):
    ds, _, reqs = real
    req = dict(reqs["case_01"], question="Recommend a single creative edit for the first shot and give its timestamp.")
    a = asks(req)
    assert a["creative"] and not a["test"]
    row, events, _ = _run(ds, req, _answer(creative_recommendations=[dict(EXTRA_CREATIVE, reference="00:00–00:03")],
                                           proposed_tests=[EXTRA_TEST]), tmp_path)
    assert json.loads(row["creative_recommendations_json"]) and _proposed(row) == []
    assert any("unrequested test dropped" in n for n in _validation(events)["rejected"])


def test_prompt_prohibits_unrequested_extras():
    text = (PROMPTS / "system.md").read_text(encoding="utf-8")
    assert "asks.creative_or_test" in text and "do not add unrequested" in text
    assert "asks.test" in text


# ----------------------------------------------------------------------------- 2./3. test variables
CUP_CREATIVE = {"ad_variant_id": "ad_102", "element": "cup count",
                "reference": "The winning still shows one Da Hong Pao oolong cup.",
                "proposed_change": "Make a two-cup version of the oolong still."}


def _test(varied, arms=("Current one-cup oolong still", "Matched two-cup oolong still")):
    return {"arms": list(arms), "varied": varied, "held_fixed": ["oolong flavor", "caption", "placement"],
            "decision_rule": "Switch to two cups if cost per fulfilled pickup falls and cancellations stay at or below 8%."}


def test_case32_flavor_test_is_rejected(real, tmp_path):
    ds, idx, reqs = real
    req = reqs["case_32"]
    ans = _answer(creative_recommendations=[CUP_CREATIVE],
                  proposed_tests=[_test(["featured flavor"], ("Tiramisu flavor still", "Oolong flavor still"))])
    row, events, _ = _run(ds, req, ans, tmp_path)
    assert _proposed(row) == []
    assert any("question asks to isolate" in n and "cup" in n for n in _validation(events)["rejected"])
    assert _no_fail(ds, idx, req, row, events)


def test_case32_cup_framing_test_is_kept(real, tmp_path):
    ds, idx, reqs = real
    req = reqs["case_32"]
    row, events, _ = _run(ds, req, _answer(creative_recommendations=[CUP_CREATIVE],
                                           proposed_tests=[_test(["Number of oolong cups shown"])]), tmp_path)
    prop = _proposed(row)
    assert len(prop) == 1 and prop[0]["varied"] == ["Number of oolong cups shown"]
    assert json.loads(row["creative_recommendations_json"])[0]["element"] == "cup count"
    assert _no_fail(ds, idx, req, row, events)


def test_generic_copy_variable_is_replaced_by_the_specific_element(real, tmp_path):
    ds, idx, reqs = real
    req = reqs["case_32"]
    row, events, _ = _run(ds, req, _answer(creative_recommendations=[CUP_CREATIVE],
                                           proposed_tests=[_test(["copy"])]), tmp_path)
    prop = _proposed(row)
    assert len(prop) == 1 and prop[0]["varied"] == ["cup count"]
    assert any("generic test variable" in n for n in _validation(events)["rejected"])


def test_prompt_requires_specific_isolated_variable():
    text = (PROMPTS / "system.md").read_text(encoding="utf-8")
    assert "never a generic word" in text and "isolate the element the question" in text


# ----------------------------------------------------------------------------- 4. dollar arithmetic
COPY_TEST = {"ad_variant_id": "ad_139", "arms": ["A: current verification sentence", "B: expected-output check sentence"],
             "varied": ["Wording of the verification instruction in the second sentence"],
             "held_fixed": ["Opening line", "Release-notes video", "Download CTA"],
             "decision_rule": "Switch to B if verified workflows cost less and verification failures stay at or below 6%."}


@pytest.mark.parametrize("cid,text", [
    ("case_636", "Book $90 in the Northeast. The $50 test fits the $60 left, with $10 to spare."),
    ("case_637", "Book the rollout first. The $30 balance gives $15 per arm, $10 short of the $25 minimum, "
                 "so the test needs $20 more."),
])
def test_rationale_amounts_derived_from_test_arithmetic_are_accepted(real, tmp_path, cid, text):
    ds, _, reqs = real
    row, events, _ = _run(ds, reqs[cid], _answer(proposed_tests=[COPY_TEST], rationale=text), tmp_path)
    assert row["rationale"] == text
    assert not [n for n in _validation(events)["rejected"] if "rationale mentions" in n]


@pytest.mark.parametrize("cid,bad", [("case_636", "$13"), ("case_637", "$27"), ("case_637", "$45")])
def test_invented_or_miscalculated_amounts_are_still_rejected(real, tmp_path, cid, bad):
    ds, _, reqs = real
    text = f"Book the rollout; the test leaves {bad} unused."
    row, events, _ = _run(ds, reqs[cid], _answer(proposed_tests=[COPY_TEST], rationale=text), tmp_path)
    assert row["rationale"] != text
    assert any(f"rationale mentions {bad}" in n for n in _validation(events)["rejected"])


def test_test_only_answer_gets_a_derived_creative_recommendation(real, tmp_path):
    ds, idx, reqs = real
    req = reqs["case_637"]
    row, events, _ = _run(ds, req, _answer(proposed_tests=[COPY_TEST]), tmp_path)
    recs = json.loads(row["creative_recommendations_json"])
    assert len(recs) == 1 and recs[0]["ad_variant_id"] == "ad_139"
    assert recs[0]["element"] == COPY_TEST["varied"][0]
    assert _no_fail(ds, idx, req, row, events)


def test_quoted_copy_reference_is_cited_to_the_ad(real, tmp_path):
    ds, idx, reqs = real
    req = reqs["case_636"]
    sentence = "Run the assigned steps and check the result in your practice organization."
    assert sentence in ds.ads["ad_139"]["ad_copy"]
    rec = {"ad_variant_id": "ad_139", "element": "second sentence of the copy", "reference": sentence,
           "proposed_change": "Spell out the expected-output check."}
    row, events, _ = _run(ds, req, _answer(creative_recommendations=[rec], proposed_tests=[COPY_TEST]), tmp_path)
    out = json.loads(row["creative_recommendations_json"])[0]
    assert out["reference"] == sentence and out["source_id"] == "ad_139"
    assert _no_fail(ds, idx, req, row, events)


# ----------------------------------------------------------------------------- 5. constraint guard
CASE25_QUOTE = "Lovable's West Coast reviewer is treating a result exactly at the quality floor as a rejection."


@pytest.mark.parametrize("constraint", [
    {"kind": "cap_pair", "scope_id": "scope_94", "ad_id": "ad_113", "amount_usd": 0},
    {"kind": "exclude_pair", "scope_id": "scope_94", "ad_id": "ad_113"},
    {"kind": "exclude_scope", "scope_id": "scope_94"},
    {"kind": "cap_scope", "scope_id": "scope_94", "amount_usd": 0},
    {"kind": "max_funded_pairs", "amount_usd": 0},
])
def test_case25_result_exactly_at_floor_cannot_be_blocked_by_model(real, tmp_path, constraint):
    ds, idx, reqs = real
    req = reqs["case_25"]
    det = _det(ds, req)
    funded = json.loads(det["allocations_json"])
    assert {(a["ad_variant_id"], a["scope"]["scope_id"]) for a in funded} == {("ad_113", "scope_94")}
    ans = _answer(constraints=[dict(constraint, quote=CASE25_QUOTE, reason="the reviewer rejects 94%")])
    row, events, _ = _run(ds, req, ans, tmp_path)
    assert row["allocations_json"] == det["allocations_json"]
    assert row["unallocated_budget_usd"] == det["unallocated_budget_usd"]
    assert _validation(events)["constraints_accepted"] == 0
    assert _no_fail(ds, idx, req, row, events)


def test_case25_replay_of_live_answer_keeps_allocation(real, tmp_path):
    """The exact first-run answer (no scope_id) and the same answer with the scope filled in."""
    ds, _, reqs = real
    req = reqs["case_25"]
    det = _det(ds, req)
    for i, sid in enumerate((None, "scope_94")):
        c = {"kind": "cap_pair", "ad_id": "ad_113", "amount_usd": 0, "quote": CASE25_QUOTE, "reason": "x"}
        if sid:
            c["scope_id"] = sid
        row, events, _ = _run(ds, req, _answer(constraints=[c]), tmp_path / str(i))
        assert row["allocations_json"] == det["allocations_json"]
        notes = _validation(events)["rejected"]
        assert notes and (sid is None or any("metric limit" in n for n in notes))


def _two_ad_scope(builder, sec_num=10):
    """One eligible scope (Boston, cap $100) with two campaign ads, both passing `ret_rate <= 10%`;
    ad_a's secondary is exactly at the limit when sec_num == 10."""
    b = builder
    b.scope("scope_b", cap=100.0, region="Boston")
    for aid, did, n in (("ad_a", "del_a", 10), ("ad_b", "del_b", 8)):
        b.ad(aid)
        b.delivery(did, "scope_b", aid, spend=100.0)
        b.outcome(did, n)
        b.secondary(did, sec_num if aid == "ad_a" else 5, 100)
        b.limit("scope_b", aid, 80.0, "2026-01-01")
    return b.build()


def _alloc(row):
    return {a["ad_variant_id"]: a["allocation_usd"] for a in json.loads(row["allocations_json"])}


def test_synthetic_boundary_pair_cannot_be_excluded_by_threshold_language(builder, tmp_path):
    ds = _two_ad_scope(builder, sec_num=10)
    q = "Only fund placements that pass. The reviewer treats a rate exactly at the 10% limit as failing in Boston."
    req = request(question=q)
    det = _det(ds, req)
    assert "ad_a" in _alloc(det)                       # 10% <= 10% passes: Python funds it
    for c in ({"kind": "exclude_pair", "scope_id": "scope_b", "ad_id": "ad_a"},
              {"kind": "cap_pair", "scope_id": "scope_b", "ad_id": "ad_a", "amount_usd": 0}):
        c.update(quote="treats a rate exactly at the 10% limit as failing in Boston", reason="x")
        row, events, fake = _run(ds, req, _answer(constraints=[c]), tmp_path / c["kind"])
        assert fake.calls and row["allocations_json"] == det["allocations_json"]
        assert any("metric limit" in n for n in _validation(events)["rejected"])


def test_synthetic_operational_ad_level_cap_is_applied(builder, tmp_path):
    ds = _two_ad_scope(builder)
    req = request(question="Only book up to $30 for ad_a in Boston this week.", budget_usd="150")
    c = {"kind": "cap_pair", "scope_id": "scope_b", "ad_id": "ad_a", "amount_usd": 30,
         "quote": "Only book up to $30 for ad_a in Boston", "reason": "client cap"}
    row, events, _ = _run(ds, req, _answer(constraints=[c]), tmp_path)
    assert _alloc(row).get("ad_a", 0) <= 30 and _validation(events)["constraints_accepted"] == 1


def test_synthetic_shared_scope_cap_is_applied_across_both_ads(builder, tmp_path):
    ds = _two_ad_scope(builder)
    req = request(question="Only book $60 in Boston in total across both ads.", budget_usd="150")
    assert sum(_alloc(_det(ds, req)).values()) > 60
    c = {"kind": "cap_scope", "scope_id": "scope_b", "amount_usd": 60,
         "quote": "Only book $60 in Boston in total", "reason": "shared cap"}
    row, events, _ = _run(ds, req, _answer(constraints=[c]), tmp_path)
    assert sum(_alloc(row).values()) == pytest.approx(60) and _validation(events)["constraints_accepted"] == 1
    assert float(row["unallocated_budget_usd"]) == pytest.approx(90)


@pytest.mark.parametrize("amount", [45, 0])
def test_synthetic_scope_cap_with_unstated_amount_is_rejected(builder, tmp_path, amount):
    ds = _two_ad_scope(builder)
    req = request(question="Only book $60 in Boston in total across both ads.", budget_usd="150")
    det = _det(ds, req)
    c = {"kind": "cap_scope", "scope_id": "scope_b", "amount_usd": amount,
         "quote": "Only book $60 in Boston in total", "reason": "x"}
    row, events, _ = _run(ds, req, _answer(constraints=[c]), tmp_path)
    assert row["allocations_json"] == det["allocations_json"]
    assert _validation(events)["constraints_accepted"] == 0


def test_synthetic_closed_market_exclusion_is_accepted(builder, tmp_path):
    ds = _two_ad_scope(builder)
    req = request(question="Boston is closed this week, so skip it.")
    c = {"kind": "exclude_scope", "scope_id": "scope_b", "quote": "Boston is closed this week", "reason": "closed"}
    row, events, _ = _run(ds, req, _answer(constraints=[c]), tmp_path)
    assert _alloc(row) == {} and _validation(events)["constraints_accepted"] == 1


def test_prompt_forbids_rejudging_limits():
    text = (PROMPTS / "system.md").read_text(encoding="utf-8")
    assert "Never use a constraint to re-judge a metric limit" in text and "exactly equal to the limit" in text


# ----------------------------------------------------------------------------- 6. references to the later shot
def _seg(ds, req, ad, ms):
    return next(s["segment_report_id"] for d in ds.ad_deliveries(ad, req["as_of"]) for s in ds.segments(d["delivery_id"], req["as_of"])
                if s["segment_start_ms"] <= ms < s["segment_end_ms"])


@pytest.mark.parametrize("cid,ref,seg", [("case_01", "00:03–00:04", "video-segment_02"),
                                         ("case_34", "00:04–00:07.8", "video-segment_473")])
def test_opening_edit_references_the_later_shot(real, tmp_path, cid, ref, seg):
    ds, idx, reqs = real
    req = reqs[cid]
    rec = {"ad_variant_id": "ad_13", "element": "opening shot", "reference": "00:00–00:03",
           "proposed_change": "Open on the stronger later shot.", "source_id": _seg(ds, req, "ad_13", 0)}
    test = {"arms": ["Current opening", "Later shot first"], "varied": ["opening shot"], "held_fixed": ["copy"],
            "decision_rule": "Switch if cost per outcome falls and the secondary limit holds."}
    row, events, _ = _run(ds, req, _answer(creative_recommendations=[rec], proposed_tests=[test]), tmp_path)
    out = json.loads(row["creative_recommendations_json"])[0]
    assert out["reference"] == ref and out["source_id"] == seg
    gold = {r["case_id"]: r for r in csv.DictReader(open(ROOT / "dataset" / "sample_output.csv", encoding="utf-8"))}
    g = json.loads(gold[cid]["creative_recommendations_json"])[0]
    assert out["reference"] == g["reference"]
    if g.get("source_id"):
        assert out["source_id"] == g["source_id"]
    assert _no_fail(ds, idx, req, row, events)


def test_reference_already_on_a_later_shot_is_kept(real, tmp_path):
    ds, _, reqs = real
    req = reqs["case_34"]
    rec = {"ad_variant_id": "ad_13", "element": "opening shot", "reference": "00:07.8–00:10",
           "proposed_change": "Open on the store shot."}
    row, _, _ = _run(ds, req, _answer(creative_recommendations=[rec]), tmp_path)
    assert json.loads(row["creative_recommendations_json"])[0]["reference"].startswith("00:07.8")


def test_non_opening_edit_keeps_its_start_reference(real, tmp_path):
    ds, _, reqs = real
    req = dict(reqs["case_01"], question="Recommend a single creative edit for the first shot and give its timestamp.")
    rec = {"ad_variant_id": "ad_13", "element": "first shot", "reference": "00:00–00:03", "proposed_change": "Brighten it."}
    row, _, _ = _run(ds, req, _answer(creative_recommendations=[rec]), tmp_path)
    assert json.loads(row["creative_recommendations_json"])[0]["reference"] == "00:00–00:03"


def test_prompt_points_references_at_the_moved_shot():
    text = (PROMPTS / "system.md").read_text(encoding="utf-8")
    assert "the later shot being moved forward" in text and "cta_per_100_plays_at_start" in text


# ----------------------------------------------------------------------------- cache invalidation
def test_prompt_version_changes_when_a_prompt_file_changes(tmp_path):
    d = tmp_path / "prompts"
    shutil.copytree(PROMPTS, d)
    v1 = prompt_version(d)
    assert v1 == prompt_version(PROMPTS)
    (d / "system.md").write_text((d / "system.md").read_text(encoding="utf-8") + "\n- One more rule.\n", encoding="utf-8")
    assert prompt_version(d) != v1


def test_new_prompt_version_misses_the_cache(real, tmp_path):
    ds, _, reqs = real
    req = reqs["case_01"]

    def run(version):
        fake = FakeProvider()
        llm = _llm(fake, tmp_path, version=version)
        build_row(ds, req, Tracer(req["case_id"], "c"), make_enricher(llm, PROMPTS, ROOT / "dataset", None))
        return len(fake.calls)

    assert run("v1") == 1
    assert run("v1") == 0           # same prompt version: served from cache
    assert run("v2") == 1           # prompt changed: old entry is not reused


# ----------------------------------------------------------------------------- run-2 findings (validation only)
@pytest.mark.parametrize("cid,bad,seg,ref", [("case_01", "03:00–04:00", "video-segment_02", "00:03–00:04"),
                                             ("case_34", "04:00–07:08", "video-segment_473", "00:04–00:07.8")])
def test_miswritten_timestamp_is_rebuilt_from_the_cited_segment(real, tmp_path, cid, bad, seg, ref):
    ds, idx, reqs = real
    req = reqs[cid]
    rec = {"ad_variant_id": "ad_13", "element": "opening shot", "reference": bad, "source_id": seg,
           "proposed_change": "Move the stronger later shot to the opening."}
    row, events, _ = _run(ds, req, _answer(creative_recommendations=[rec], proposed_tests=[EXTRA_TEST]), tmp_path)
    out = json.loads(row["creative_recommendations_json"])[0]
    assert out["reference"] == ref and out["source_id"] == seg
    assert any("rebuilt as" in n for n in _validation(events)["rejected"])
    assert _no_fail(ds, idx, req, row, events)


def test_out_of_range_timestamp_without_valid_cited_segment_is_still_dropped(real, tmp_path):
    ds, _, reqs = real
    rec = {"ad_variant_id": "ad_13", "element": "opening shot", "reference": "03:00–04:00",
           "source_id": "video-segment_999", "proposed_change": "Move it."}
    row, _, _ = _run(ds, reqs["case_01"], _answer(creative_recommendations=[rec]), tmp_path)
    assert "reference" not in json.loads(row["creative_recommendations_json"])[0]


CASE25_LIVE_RATIONALE = ("The West Coast reviewer's decision to treat a 94% verification rate as a rejection disqualifies "
                         "ad_113, which was the only eligible ad in scope_94. Consequently, no spend can be allocated.")


def test_rationale_relying_on_rejected_blocking_constraint_is_replaced(real, tmp_path):
    ds, idx, reqs = real
    req = reqs["case_25"]
    c = {"kind": "exclude_pair", "scope_id": "scope_94", "ad_id": "ad_113", "quote": CASE25_QUOTE, "reason": "x"}
    row, events, _ = _run(ds, req, _answer(constraints=[c], rationale=CASE25_LIVE_RATIONALE), tmp_path)
    det = _det(ds, req)
    assert row["rationale"] == det["rationale"] and row["allocations_json"] == det["allocations_json"]
    assert any("rationale replaced" in n for n in _validation(events)["rejected"])
    assert _no_fail(ds, idx, req, row, events)


def test_rationale_kept_when_rejected_constraint_is_not_relied_on(real, tmp_path):
    ds, _, reqs = real
    req = reqs["case_25"]
    c = {"kind": "exclude_pair", "scope_id": "scope_94", "ad_id": "ad_113", "quote": CASE25_QUOTE, "reason": "x"}
    text = "Fund the West Coast placement; a result exactly at the floor passes the operator."
    row, _, _ = _run(ds, req, _answer(constraints=[c], rationale=text), tmp_path)
    assert row["rationale"] == text


def test_generic_only_test_variable_is_rejected(real, tmp_path):
    ds, idx, reqs = real
    req = reqs["case_30"]
    rec = {"ad_variant_id": "ad_135", "element": "copy", "proposed_change": "Review demos, not diffs."}
    test = {"arms": ["ad_135", "ad_137"], "varied": ["copy"], "held_fixed": ["cta", "media"],
            "decision_rule": "Adopt the variant with the lower cost per outcome if failures stay at or below 16%."}
    row, events, _ = _run(ds, req, _answer(creative_recommendations=[rec], proposed_tests=[test]), tmp_path)
    assert _proposed(row) == []
    assert any("generic and no specific element" in n for n in _validation(events)["rejected"])
    assert _no_fail(ds, idx, req, row, events)
