"""Adversarial tests for evidence selection, metric status and allocation."""
from __future__ import annotations

import itertools
import random

import pytest

from agent.allocator import Spec, allocate
from agent.data import CONFIRMED, INVALID, PENDING, UNAVAILABLE
from agent.metrics import case_pairs, meets
from conftest import request


def _two_ads(b, spend=(100.0, 100.0)):
    b.scope("s1", cap=200.0)
    b.ad("a1"); b.ad("a2")
    b.delivery("d1", "s1", "a1", spend[0]); b.delivery("d2", "s1", "a2", spend[1])


def _alloc(ds, req, spec=None):
    pairs = case_pairs(ds, req)
    return pairs, allocate(pairs, float(req["budget_usd"]), spec)


# ---- future-dated evidence ------------------------------------------------------
def test_future_secondary_report_is_hidden_and_pending_blocks_funding(builder):
    _two_ads(builder)
    builder.outcome("d1", 20); builder.outcome("d2", 10)
    builder.secondary("d1", None, 20, reported="2026-01-09", settles="2026-01-12")
    builder.secondary("d1", 0, 20, reported="2026-01-12")          # after as_of: must be ignored
    builder.secondary("d2", 1, 20)
    ds = builder.build()
    pairs, res = _alloc(ds, request())
    p1 = next(p for p in pairs if p.ad_id == "a1")
    assert p1.sec_status == PENDING and p1.sec_value is None and p1.meets_limit is None
    assert p1.hidden_future, "the future report must be recorded as hidden"
    assert [a for _, a, _ in res["chosen"].allocations] == ["a2"]


def test_future_outcome_snapshot_ignored(builder):
    _two_ads(builder)
    builder.outcome("d1", 5); builder.outcome("d1", 50, reported="2026-01-11")
    ds = builder.build()
    p = case_pairs(ds, request())[0]
    assert p.outcomes == 5


# ---- conflicting snapshots -------------------------------------------------------
def test_later_dashboard_snapshot_is_skipped(builder):
    _two_ads(builder)
    builder.outcome("d1", 10, reported="2026-01-03", definition="Signed seven-day reconciliation.")
    builder.outcome("d1", 30, reported="2026-01-06", definition="Operational dashboard export. Rolling 14-day submissions.")
    ds = builder.build()
    assert case_pairs(ds, request())[0].outcomes == 10


def test_signed_review_replaces_cumulative_snapshot(builder):
    _two_ads(builder)
    builder.outcome("d1", 228, reported="2026-01-03")
    builder.outcome("d1", 108, reported="2026-01-05", definition="Signed review replacing the cumulative snapshot.")
    ds = builder.build()
    assert case_pairs(ds, request())[0].outcomes == 108


def test_open_review_is_pending_not_zero(builder):
    _two_ads(builder)
    builder.outcome("d1", None, settles="2026-01-15", definition="Qualification review still open for this cohort.")
    ds = builder.build()
    p = case_pairs(ds, request())[0]
    assert p.outcome_status == PENDING and p.outcomes is None and p.primary_value is None


# ---- superseded limits ---------------------------------------------------------------
def test_signed_limit_supersedes_provisional_and_future_versions_ignored(builder):
    _two_ads(builder)
    for d in ("d1", "d2"):
        builder.outcome(d, 10); builder.secondary(d, 0, 10)
    builder.limit("s1", "a1", 90, "2026-01-05", reason="Provisional clearance before the placement review.")
    builder.limit("s1", "a1", 40, "2026-01-08", reason="Signed placement clearance for the current rollout.")
    builder.limit("s1", "a1", 10, "2026-01-11", reason="Revised clearance after the next inventory check.")
    builder.limit("s1", "a2", 5, "2026-01-11", reported="2026-01-09", reason="Next window (reported early).")
    ds = builder.build()
    lim = ds.ad_limit("s1", "a1", "2026-01-10")
    assert lim.value == 40 and lim.status == CONFIRMED
    assert ds.ad_limit("s1", "a2", "2026-01-10").status == UNAVAILABLE


# ---- zero caps & eligibility -------------------------------------------------------------
def test_zero_scope_cap_and_zero_ad_limit_block_funding(builder):
    builder.scope("s0", cap=0.0); builder.scope("s1", cap=100.0)
    builder.ad("a1"); builder.ad("a2")
    builder.delivery("d0", "s0", "a1"); builder.delivery("d1", "s1", "a1"); builder.delivery("d2", "s1", "a2")
    for d in ("d0", "d1", "d2"):
        builder.outcome(d, 20); builder.secondary(d, 0, 20)
    builder.limit("s1", "a1", 0.0, "2026-01-08")
    ds = builder.build()
    pairs, res = _alloc(ds, request())
    funded = {(s, a) for s, a, _ in res["chosen"].allocations}
    assert funded == {("s1", "a2")}
    assert "$0" in res["blocked"]["s0|a1"] and "$0" in res["blocked"]["s1|a1"]


def test_ineligible_scope_with_better_numbers_is_not_funded(builder):
    builder.scope("good", eligible=1, cap=100.0); builder.scope("trap", eligible=0, cap=None)
    builder.ad("a1")
    builder.delivery("d1", "good", "a1"); builder.delivery("d2", "trap", "a1")
    builder.outcome("d1", 10); builder.outcome("d2", 99)
    builder.secondary("d1", 0, 10); builder.secondary("d2", 0, 99)
    ds = builder.build()
    _, res = _alloc(ds, request())
    assert [(s, a) for s, a, _ in res["chosen"].allocations] == [("good", "a1")]


def test_peer_ads_are_never_funded(builder):
    builder.scope("s1"); builder.ad("peer", source="peer")
    builder.delivery("d1", "s1", "peer"); builder.outcome("d1", 50); builder.secondary("d1", 0, 50)
    ds = builder.build()
    _, res = _alloc(ds, request())
    assert res["chosen"].allocations == [] and res["unallocated"] == 150


# ---- secondary boundaries ----------------------------------------------------------------
@pytest.mark.parametrize("op,value,limit,expected", [
    ("<=", 10.0, 10.0, True), ("<=", 10.0001, 10.0, False), (">=", 90.0, 90.0, True), (">=", 89.99, 90.0, False),
    ("<=", None, 10.0, None)])
def test_meets_boundaries(op, value, limit, expected):
    assert meets(value, op, limit) is expected


def test_rate_exactly_at_floor_is_funded(builder):
    _two_ads(builder)
    builder.outcome("d1", 10); builder.secondary("d1", 9, 10)   # 90% >= 90%
    ds = builder.build()
    _, res = _alloc(ds, request(secondary_operator=">=", secondary_limit_pct="90"))
    assert res["chosen"].allocations


# ---- missing outcomes & misleading funnel metrics -------------------------------------------
def test_missing_reports_are_unavailable_not_zero(builder):
    _two_ads(builder)
    ds = builder.build()
    p = case_pairs(ds, request())[0]
    assert p.outcome_status == UNAVAILABLE and p.outcomes is None
    assert p.sec_status == UNAVAILABLE and p.sec_value is None and p.meets_limit is None


def test_zero_outcomes_never_gives_a_cost(builder):
    _two_ads(builder)
    builder.outcome("d1", 0); builder.secondary("d1", 0, 5)
    ds = builder.build()
    p = case_pairs(ds, request())[0]
    assert p.outcomes == 0 and p.primary_value is None and p.fundable_reason()


def test_funnel_volume_is_not_the_outcome(builder):
    _two_ads(builder)
    builder.outcome("d1", 500, event="clicks_to_store", stage="funnel")
    builder.outcome("d1", 5); builder.outcome("d2", 10)
    builder.secondary("d1", 0, 5); builder.secondary("d2", 0, 10)
    ds = builder.build()
    pairs, res = _alloc(ds, request(budget_usd="100"))
    assert next(p for p in pairs if p.ad_id == "a1").outcomes == 5
    assert res["chosen"].allocations[0][1] == "a2"


def test_only_invalid_snapshot_is_invalid(builder):
    _two_ads(builder)
    builder.outcome("d1", 40, definition="Dashboard placeholder. The signed report controls the decision.")
    ds = builder.build()
    p = case_pairs(ds, request())[0]
    assert p.outcome_status == INVALID and p.outcomes is None


# ---- allocation quality ----------------------------------------------------------------------
def test_shared_scope_cap_and_budget_reconcile(builder):
    builder.scope("s1", cap=120.0); builder.ad("a1"); builder.ad("a2")
    builder.delivery("d1", "s1", "a1"); builder.delivery("d2", "s1", "a2")
    builder.outcome("d1", 20); builder.outcome("d2", 15)
    builder.secondary("d1", 0, 20); builder.secondary("d2", 0, 15)
    builder.limit("s1", "a1", 50, "2026-01-08")
    ds = builder.build()
    _, res = _alloc(ds, request(budget_usd="200"))
    allocs = res["chosen"].allocations
    assert allocs == [("s1", "a1", 50.0), ("s1", "a2", 70.0)]
    assert res["unallocated"] == 80 and res["proven_optimal"]


def test_milp_beats_greedy_with_blocks(builder):
    builder.scope("s1", cap=160.0); builder.ad("a1"); builder.ad("a2")
    builder.delivery("d1", "s1", "a1", 1000); builder.delivery("d2", "s1", "a2", 1000)
    builder.outcome("d1", 108); builder.outcome("d2", 156)
    builder.secondary("d1", 0, 10); builder.secondary("d2", 0, 10)
    ds = builder.build()
    pairs = case_pairs(ds, request(objective="max_confirmed_outcomes"))
    spec = Spec(blocks={("s1", "a1"): 150.0, ("s1", "a2"): 71.0}, max_funded_pairs=1, floor_projection=True)
    res = allocate(pairs, 160.0, spec)
    greedy = next(s for s in res["strategies"] if s["strategy"] == "greedy_efficiency")
    assert greedy["allocations"][0]["ad_id"] == "a2"
    assert res["chosen"].strategy == "milp" and res["chosen"].allocations == [("s1", "a1", 150.0)]


def test_milp_matches_brute_force_on_random_instances(builder):
    """Exhaustive $1-grid search confirms the solver optimum on small random problems."""
    from agent.metrics import PairMetrics
    rng = random.Random(7)
    for _ in range(25):
        pairs = []
        for i in range(3):
            sc = f"s{rng.randint(0, 1)}"
            pairs.append(PairMetrics(scope_id=sc, ad_id=f"a{i}", eligible=True, scope_cap=float(rng.randint(5, 15)),
                                     ad_source="campaign", delivery_ids=[], spend_usd=100, clicks=0, impressions=0,
                                     outcomes=rng.randint(1, 30), outcome_status=CONFIRMED, outcome_refs=[],
                                     sec_numerator=0, sec_denominator=1, sec_value=0, sec_status=CONFIRMED, sec_refs=[],
                                     meets_limit=True, primary_name="cost_per_outcome", primary_value=1.0,
                                     primary_status=CONFIRMED, efficiency=rng.uniform(0.1, 1),
                                     ad_limit=float(rng.randint(2, 12)), ad_limit_ref=None, ad_limit_reason=""))
        # same scope -> same cap
        caps = {}
        for p in pairs:
            p.scope_cap = caps.setdefault(p.scope_id, p.scope_cap)
        budget = float(rng.randint(5, 25))
        spec = Spec(group_caps=[(frozenset({"a0", "a2"}), float(rng.randint(3, 15)), "test")])
        res = allocate(pairs, budget, spec)
        prob = res["problem"]
        best = 0.0
        for xs in itertools.product(*[range(0, 13) for _ in pairs]):
            alloc = [(p.scope_id, p.ad_id, float(x)) for p, x in zip(pairs, xs) if x]
            ok, val, _ = prob.evaluate(alloc)
            if ok:
                best = max(best, val)
        assert res["chosen"].objective_value >= best - 1e-6
        assert res["proven_optimal"]


def test_same_video_with_different_playback_window_is_not_single_element_credit():
    """ab-test_127 serves one video to both arms but plays different windows, and its CTA differs too:
    the result cannot be credited to the CTA alone."""
    from pathlib import Path

    from agent.data import Dataset
    from agent.planner import analyze_comparisons, gather
    from agent.trace import Tracer
    root = Path(__file__).resolve().parents[2]
    ds = Dataset(root / "dataset")
    req = next(r for r in ds.load_requests(root / "dataset" / "marketing_requests.csv") if r["case_id"] == "case_127")
    tr = Tracer(req["case_id"], "t")
    comps = analyze_comparisons(ds, req, gather(ds, req, tr), tr)
    c = next(c for c in comps if c["comparison_id"] == "ab-test_127")
    assert any("playback window" in v for v in c["varied"]) and not c["isolates_single_element"]
