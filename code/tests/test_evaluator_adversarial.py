"""The evaluator must catch deliberately broken plans (and pass valid ones)."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from agent.data import Dataset
from agent.output import HEADER
from agent.planner import build_row
from agent.trace import Tracer
from evaluation.checks import FAIL, PASS, WARN, SourceIndex, check_case

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def real():
    ds = Dataset(ROOT / "dataset")
    reqs = {r["case_id"]: r for r in ds.load_requests(ROOT / "dataset" / "sample_marketing_requests.csv")}
    reqs.update({r["case_id"]: r for r in ds.load_requests(ROOT / "dataset" / "marketing_requests.csv")})
    return ds, SourceIndex(ds), reqs


def _row(ds, req):
    tr = Tracer(req["case_id"], "test")
    row = build_row(ds, req, tr)
    return row, tr.events


def _status(v, name_part):
    return [c.status for c in v.checks if name_part in c.name]


def _mut(row, col, fn):
    r = dict(row)
    val = json.loads(r[col])
    fn(val)
    r[col] = json.dumps(val, separators=(",", ":"))
    return r


def _eval(real, case, row, trace=None):
    ds, idx, reqs = real
    return check_case(ds, idx, reqs[case], row, trace)


# ---------------------------------------------------------------- valid rows pass
@pytest.mark.parametrize("case", ["case_01", "case_02", "case_03", "case_12", "case_26"])
def test_valid_agent_rows_pass_hard_checks(real, case):
    ds, _, reqs = real
    row, tr = _row(ds, reqs[case])
    v = _eval(real, case, row, tr)
    assert not [c for c in v.checks if c.status == FAIL], v.reason()


# ---------------------------------------------------------------- decision violations
def test_over_budget_and_unreconciled(real):
    ds, _, reqs = real
    row, _ = _row(ds, reqs["case_01"])
    bad = dict(row, unallocated_budget_usd="40")
    assert FAIL in _status(_eval(real, "case_01", bad), "budget reconciliation")
    over = _mut(row, "allocations_json", lambda a: a.append({"ad_variant_id": "ad_13", "scope": {"scope_id": "scope_29"}, "allocation_usd": 30}))
    v = _eval(real, "case_01", dict(over, unallocated_budget_usd="-15"))
    assert FAIL in _status(v, "budget reconciliation")


def test_scope_cap_exceeded(real):
    ds, _, reqs = real
    row, _ = _row(ds, reqs["case_02"])          # scope_54 cap $77
    bad = _mut(row, "allocations_json", lambda a: [x.update(allocation_usd=90) for x in a if x["scope"]["scope_id"] == "scope_54"])
    bad["unallocated_budget_usd"] = "4"
    v = _eval(real, "case_02", bad)
    assert FAIL in _status(v, "eligibility, caps")
    assert "exceeds scope cap" in v.reason()


def test_shared_scope_cap_across_two_ads(real):
    ds, _, reqs = real
    row, _ = _row(ds, reqs["case_26"])          # scope_70 shared by ad_120 and ad_117
    def shift(a):  # move $35 from California into Florida: ad_120 $25 + ad_117 $85 = $110 > shared $105 cap
        for x in a:
            if x["scope"]["scope_id"] == "scope_70" and x["ad_variant_id"] == "ad_117":
                x["allocation_usd"] += 35
            elif x["scope"]["scope_id"] != "scope_70":
                x["allocation_usd"] -= 35
    bad = _mut(row, "allocations_json", shift)
    v = _eval(real, "case_26", bad)
    assert PASS in _status(v, "budget reconciliation")
    assert "scope_70 total" in v.reason() and "exceeds scope cap" in v.reason()


def test_ad_limit_exceeded_uses_in_force_version(real):
    ds, _, reqs = real
    row, _ = _row(ds, reqs["case_01"])          # ad-limit_01 caps ad_12 Boston at $55
    bad = _mut(row, "allocations_json", lambda a: [x.update(allocation_usd=65) for x in a if x["ad_variant_id"] == "ad_12"])
    bad["unallocated_budget_usd"] = "5"
    v = _eval(real, "case_01", bad)
    assert "in-force ad limit" in v.reason()


def test_zero_cap_scope_funded(real):
    ds, _, reqs = real
    row, _ = _row(ds, reqs["case_03"])          # scope_115 has a $0 cap
    bad = _mut(row, "allocations_json", lambda a: a.append({"ad_variant_id": "ad_06", "scope": {"scope_id": "scope_115"}, "allocation_usd": 10}))
    bad["unallocated_budget_usd"] = str(float(row["unallocated_budget_usd"]) - 10)
    assert "exceeds scope cap $0" in _eval(real, "case_03", bad).reason()


def test_ineligible_scope_funded(real):
    ds, _, reqs = real
    row, _ = _row(ds, reqs["case_02"])          # scope_35: the 30-request ineligible audience
    bad = _mut(row, "allocations_json", lambda a: a.append({"ad_variant_id": "ad_01", "scope": {"scope_id": "scope_35"}, "allocation_usd": 17}))
    bad["unallocated_budget_usd"] = "0"
    assert "is not eligible" in _eval(real, "case_02", bad).reason()


def test_scope_from_another_case(real):
    ds, _, reqs = real
    row, _ = _row(ds, reqs["case_01"])
    bad = _mut(row, "allocations_json", lambda a: a.append({"ad_variant_id": "ad_05", "scope": {"scope_id": "scope_54"}, "allocation_usd": 15}))
    bad["unallocated_budget_usd"] = "0"
    assert "not a scope of case_01" in _eval(real, "case_01", bad).reason()


def test_pending_secondary_pair_funded(real):
    ds, _, reqs = real
    row, _ = _row(ds, reqs["case_01"])          # ad_12 Seattle: uninstall report pending at cutoff
    bad = _mut(row, "allocations_json", lambda a: a.append({"ad_variant_id": "ad_12", "scope": {"scope_id": "scope_29"}, "allocation_usd": 15}))
    bad["unallocated_budget_usd"] = "0"
    v = _eval(real, "case_01", bad)
    assert "secondary metric is pending" in v.reason()


def test_failing_secondary_pair_funded(real):
    ds, _, reqs = real
    row, _ = _row(ds, reqs["case_01"])          # ad_13 Boston misses the limit (12%)
    bad = _mut(row, "allocations_json", lambda a: a.append({"ad_variant_id": "ad_13", "scope": {"scope_id": "scope_110"}, "allocation_usd": 15}))
    bad["unallocated_budget_usd"] = "0"
    assert "misses the secondary limit" in _eval(real, "case_01", bad).reason()


def test_suboptimal_plan_is_warned(real):
    ds, _, reqs = real
    row, _ = _row(ds, reqs["case_02"])
    bad = _mut(row, "allocations_json", lambda a: [x.update(allocation_usd=x["allocation_usd"] - 20) for x in a])
    bad["unallocated_budget_usd"] = str(float(row["unallocated_budget_usd"]) + 40)
    assert WARN in _status(_eval(real, "case_02", bad), "plan objective")


def test_block_booked_partially(real):
    ds, _, reqs = real
    row, _ = _row(ds, reqs["case_54"])          # indivisible $150 block
    bad = _mut(row, "allocations_json", lambda a: [x.update(allocation_usd=100) for x in a])
    bad["unallocated_budget_usd"] = "60"
    assert "whole $150.0 block" in _eval(real, "case_54", bad).reason()


# ---------------------------------------------------------------- reasoning violations
def test_wrong_metric_value(real):
    ds, _, reqs = real
    row, _ = _row(ds, reqs["case_01"])
    bad = _mut(row, "decision_metrics_json", lambda m: m[0]["primary"].update(value=m[0]["primary"]["value"] + 3))
    assert "primary" in _eval(real, "case_01", bad).reason()


def test_missing_value_reported_as_zero(real):
    ds, _, reqs = real
    row, _ = _row(ds, reqs["case_01"])
    def zero(m):
        for x in m:
            if x["secondary"]["status"] == "pending":
                x["secondary"].update(value=0, status="confirmed", meets_limit=True)
    v = _eval(real, "case_01", _mut(row, "decision_metrics_json", zero))
    assert "missing secondary reported as 0" in v.reason()


def test_meets_limit_flipped(real):
    ds, _, reqs = real
    row, _ = _row(ds, reqs["case_01"])
    def flip(m):
        for x in m:
            if x["secondary"]["meets_limit"] is False:
                x["secondary"]["meets_limit"] = True
    assert "meets_limit True wrong" in _eval(real, "case_01", _mut(row, "decision_metrics_json", flip)).reason()


def test_boundary_value_wrongly_failed(real):
    ds, _, reqs = real
    row, _ = _row(ds, reqs["case_25"])          # Lovable: a result exactly at the >= floor
    def fail_boundary(m):
        for x in m:
            if x["secondary"]["value"] == x["secondary"]["limit"]:
                x["secondary"]["meets_limit"] = False
    bad = _mut(row, "decision_metrics_json", fail_boundary)
    assert bad != row, "fixture expects a boundary pair in case_25"
    assert "meets_limit False wrong" in _eval(real, "case_25", bad).reason()


def test_funnel_count_used_as_outcome(real):
    ds, _, reqs = real
    row, _ = _row(ds, reqs["case_22"])          # PUMA: installs (funnel) vs first orders
    def inflate(m):
        x = m[0]
        x["qualifying_outcomes"] = (x["qualifying_outcomes"] or 0) * 3 + 7
    assert "outcomes" in _eval(real, "case_22", _mut(row, "decision_metrics_json", inflate)).reason()


def test_bad_comparison_id_and_arm_numbers(real):
    ds, _, reqs = real
    row, _ = _row(ds, reqs["case_01"])
    bad = _mut(row, "comparisons_json", lambda c: c[0].update(comparison_id="ab-test_99999"))
    assert "unknown comparison_id" in _eval(real, "case_01", bad).reason()
    bad = _mut(row, "comparisons_json", lambda c: c[0]["arm_results"][0].update(qualifying_outcomes=40))
    assert "outcomes 40" in _eval(real, "case_01", bad).reason()


def test_proposed_test_cost_inconsistent(real):
    ds, _, reqs = real
    row, _ = _row(ds, reqs["case_636"])
    bad = _mut(row, "comparisons_json", lambda c: c.append({
        "status": "proposed", "comparison_id": None, "arms": ["A", "B"], "varied": ["copy"], "held_fixed": ["audience"],
        "decision_rule": "switch if cheaper", "estimated_cost_usd": 50, "available_for_test_usd": 999, "fits_budget": True}))
    assert "available_for_test_usd" in _eval(real, "case_636", bad).reason()


def test_creative_timestamp_outside_video_and_misquoted_copy(real):
    ds, _, reqs = real
    row, _ = _row(ds, reqs["case_01"])
    bad = _mut(row, "creative_recommendations_json", lambda r: r.append(
        {"ad_variant_id": "ad_13", "element": "video opening", "proposed_change": "x", "reference": "00:41–00:44"}))
    assert "beyond video end" in _eval(real, "case_01", bad).reason()
    bad = _mut(row, "creative_recommendations_json", lambda r: r.append(
        {"ad_variant_id": "ad_12", "element": "first sentence of the copy", "proposed_change": "x",
         "reference": "Free coffee for everyone today."}))
    assert "quoted copy not found" in _eval(real, "case_01", bad).reason()


# ---------------------------------------------------------------- evidence violations
def test_future_dated_and_unknown_citations(real):
    ds, _, reqs = real
    row, _ = _row(ds, reqs["case_01"])
    bad = _mut(row, "evidence_refs_json", lambda e: e.append({"source_id": "secondary-report_05", "detail": "0 uninstalls"}))
    v = _eval(real, "case_01", bad)
    assert FAIL in _status(v, "citations respect cutoff")
    bad = _mut(row, "evidence_refs_json", lambda e: e.append({"source_id": "outcome-report_999999", "detail": "x"}))
    assert FAIL in _status(_eval(real, "case_01", bad), "cited sources exist")


def test_citation_from_other_client(real):
    ds, _, reqs = real
    row, _ = _row(ds, reqs["case_01"])
    bad = _mut(row, "evidence_refs_json", lambda e: e.append({"source_id": "outcome-report_10", "detail": "IKEA NYC"}))
    assert FAIL in _status(_eval(real, "case_01", bad), "citations belong to this case")


def test_trace_missing_retrieval_or_wrong_cutoff(real):
    ds, _, reqs = real
    row, tr = _row(ds, reqs["case_01"])
    no_brief = [e for e in tr if e.get("name") != "get_brief"]
    assert FAIL in _status(_eval(real, "case_01", row, no_brief), "trace: evidence retrieved")
    leaked = copy.deepcopy(tr)
    for e in leaked:
        if e.get("name") == "get_pair_evidence":
            e["args"]["as_of"] = "2026-06-30"
            break
    assert FAIL in _status(_eval(real, "case_01", row, leaked), "trace: cutoff passed to tools")


# ---------------------------------------------------------------- format violations
def test_malformed_json_and_wrong_header(real):
    ds, _, reqs = real
    row, _ = _row(ds, reqs["case_01"])
    assert FAIL in _status(_eval(real, "case_01", dict(row, comparisons_json="{not json")), "comparisons_json structure")
    assert FAIL in _status(_eval(real, "case_01", dict(row, creative_recommendations_json='{"a":1}')), "structure")
    renamed = {("allocation_json" if k == "allocations_json" else k): v for k, v in row.items()}
    renamed["allocations_json"] = row["allocations_json"]
    assert FAIL in _status(_eval(real, "case_01", renamed), "header")
    assert list(row) == HEADER


def test_missing_requested_deliverable_is_warned(real):
    ds, _, reqs = real
    row, _ = _row(ds, reqs["case_01"])          # asks for an opening-shot test with a timestamp
    assert WARN in _status(_eval(real, "case_01", row), "request deliverables")


def test_over_crediting_a_single_element_is_flagged(real):
    ds, _, reqs = real
    row, _ = _row(ds, reqs["case_32"])          # ab-test_32: one image changed in cup count AND flavor
    assert WARN not in _status(_eval(real, "case_32", row), "comparisons")
    def overclaim(c):
        for x in c:
            if x["status"] == "analyzed":
                x.update(varied=["cup count"], isolates_single_element=True,
                         finding=x["finding"] + " Only one served element differs, so the result can be credited to it.")
    v = _eval(real, "case_32", _mut(row, "comparisons_json", overclaim))
    assert "credits a single element" in v.reason()
