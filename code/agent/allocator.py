"""Budget allocation over fundable (scope, ad) pairs.

Model: each funded dollar on pair p returns ``efficiency_p`` objective units
(outcomes per $ for cost/volume objectives, net USD per $ for net value), i.e. the
historical rate is assumed to hold. Indivisible blocks are valued as a whole, with
an optional round-down of projected outcomes when the request asks for it.

Constraints: total budget, shared scope caps, per-pair ad caps, request group caps
(e.g. one cap shared by two ads), indivisible blocks, a maximum number of funded
pairs, minimum confirmed outcomes, and request exclusions.

Strategies compared on every case (all results are recorded in the trace):
  * greedy_efficiency  -- fill pairs in descending efficiency order (the policy the
                          worked samples follow)
  * milp               -- exact mixed-integer optimum of the same model (scipy HiGHS);
                          the only strategy allowed to claim optimality, and only when
                          the solver reports an optimal status
  * best_single_pair   -- baseline: all money in one pair
  * proportional       -- baseline: budget split in proportion to efficiency

The greedy plan is kept unless the MILP finds a strictly better objective value.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

from .metrics import PairMetrics

INF = float("inf")
TOL = 1e-6


@dataclass
class Spec:
    """Deterministic constraints derived from the request (and validated LLM output)."""
    exclude_scopes: set[str] = field(default_factory=set)
    exclude_pairs: set[tuple[str, str]] = field(default_factory=set)
    only_scopes: set[str] | None = None
    only_ads: set[str] | None = None
    extra_pair_caps: dict[tuple[str, str], float] = field(default_factory=dict)
    extra_scope_caps: dict[str, float] = field(default_factory=dict)
    group_caps: list[tuple[frozenset[str], float, str]] = field(default_factory=list)  # (ad_ids, cap, source)
    blocks: dict[tuple[str, str], float] = field(default_factory=dict)   # indivisible amounts
    max_funded_pairs: int | None = None
    min_outcomes: int | None = None
    floor_projection: bool = False
    reserve_usd: float = 0.0
    notes: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {"exclude_scopes": sorted(self.exclude_scopes),
                "exclude_pairs": sorted(map(list, self.exclude_pairs)),
                "only_scopes": sorted(self.only_scopes) if self.only_scopes is not None else None,
                "only_ads": sorted(self.only_ads) if self.only_ads is not None else None,
                "extra_pair_caps": {f"{k[0]}|{k[1]}": v for k, v in self.extra_pair_caps.items()},
                "extra_scope_caps": self.extra_scope_caps,
                "group_caps": [{"ad_ids": sorted(g), "cap": c, "source": s} for g, c, s in self.group_caps],
                "blocks": {f"{k[0]}|{k[1]}": v for k, v in self.blocks.items()},
                "max_funded_pairs": self.max_funded_pairs, "min_outcomes": self.min_outcomes,
                "floor_projection": self.floor_projection, "reserve_usd": self.reserve_usd,
                "notes": self.notes}


@dataclass
class Plan:
    strategy: str
    allocations: list[tuple[str, str, float]]  # (scope_id, ad_id, usd) in funding order
    objective_value: float
    unallocated: float
    proven_optimal: bool = False
    note: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {"strategy": self.strategy, "objective_value": round(self.objective_value, 4),
                "unallocated": round(self.unallocated, 2), "proven_optimal": self.proven_optimal,
                "note": self.note,
                "allocations": [{"scope_id": s, "ad_id": a, "usd": round(u, 2)} for s, a, u in self.allocations]}


def money(x: float) -> float:
    """Whole cents, rounded down so no cap is exceeded."""
    return math.floor(x * 100 + 1e-6) / 100


def candidates(pairs: list[PairMetrics], spec: Spec) -> tuple[list[PairMetrics], dict[str, str]]:
    keep, blocked = [], {}
    for p in pairs:
        why = p.fundable_reason()
        if why is None:
            if p.scope_id in spec.exclude_scopes or p.key in spec.exclude_pairs:
                why = "excluded by request constraints"
            elif spec.only_scopes is not None and p.scope_id not in spec.only_scopes:
                why = "outside the scopes the request allows"
            elif spec.only_ads is not None and p.ad_id not in spec.only_ads:
                why = "outside the ads the request allows"
            elif spec.min_outcomes is not None and (p.outcomes or 0) < spec.min_outcomes:
                why = f"fewer than {spec.min_outcomes} confirmed outcomes"
            elif min(spec.extra_pair_caps.get(p.key, INF), spec.extra_scope_caps.get(p.scope_id, INF)) <= 0:
                why = "request sets a $0 cap"
        if why is None:
            keep.append(p)
        else:
            blocked[f"{p.scope_id}|{p.ad_id}"] = why
    keep.sort(key=lambda p: (-p.efficiency, p.scope_id, p.ad_id))
    return keep, blocked


class Problem:
    def __init__(self, cands: list[PairMetrics], spec: Spec, budget: float):
        self.c, self.spec, self.budget = cands, spec, budget
        self.pair_cap = {}
        for p in cands:
            cap = INF if p.ad_limit is None else p.ad_limit
            self.pair_cap[p.key] = min(cap, spec.extra_pair_caps.get(p.key, INF))
        self.scope_cap = {}
        for p in cands:
            c = INF if p.scope_cap is None else p.scope_cap
            self.scope_cap[p.scope_id] = min(c, spec.extra_scope_caps.get(p.scope_id, INF))
        self.groups = [(g, cap) for g, cap, _ in spec.group_caps]

    def block_value(self, p: PairMetrics, amt: float) -> float:
        if not self.spec.floor_projection or p.outcomes is None or not p.spend_usd:
            return amt * p.efficiency
        proj = math.floor(amt * p.outcomes / p.spend_usd + 1e-9)
        if p.primary_name == "net_value":
            # contribution per outcome net of incentive = (historical net value + spend) / outcomes
            per = (p.primary_value + p.spend_usd) / p.outcomes if p.outcomes else 0.0
            return proj * per - amt
        return float(proj)

    def room(self, p: PairMetrics, used: dict, scope_used: dict, group_used: list, rem: float) -> float:
        r = min(self.pair_cap[p.key] - used.get(p.key, 0.0), self.scope_cap[p.scope_id] - scope_used.get(p.scope_id, 0.0), rem)
        for i, (g, cap) in enumerate(self.groups):
            if p.ad_id in g:
                r = min(r, cap - group_used[i])
        return r

    def evaluate(self, alloc: list[tuple[str, str, float]]) -> tuple[bool, float, str]:
        """Independent feasibility check + objective value."""
        by = {p.key: p for p in self.c}
        tot, used_s, used_g = 0.0, {}, [0.0] * len(self.groups)
        val = 0.0
        for s, a, u in alloc:
            p = by.get((s, a))
            if p is None:
                return False, 0.0, f"{s}|{a} is not a fundable candidate"
            if u > self.pair_cap[p.key] + TOL:
                return False, 0.0, f"{s}|{a} exceeds its ad cap"
            if p.key in self.spec.blocks and abs(u - self.spec.blocks[p.key]) > TOL:
                return False, 0.0, f"{s}|{a} must be booked as a whole block"
            used_s[s] = used_s.get(s, 0.0) + u
            for i, (g, _) in enumerate(self.groups):
                if a in g:
                    used_g[i] += u
            tot += u
            val += self.block_value(p, u) if p.key in self.spec.blocks else u * p.efficiency
        if tot > self.budget + TOL:
            return False, 0.0, "over budget"
        for s, u in used_s.items():
            if u > self.scope_cap[s] + TOL:
                return False, 0.0, f"scope {s} over cap"
        for i, (g, cap) in enumerate(self.groups):
            if used_g[i] > cap + TOL:
                return False, 0.0, f"group cap {sorted(g)} exceeded"
        if self.spec.max_funded_pairs is not None and len(alloc) > self.spec.max_funded_pairs:
            return False, 0.0, "too many funded pairs"
        return True, val, ""

    # -- strategies ---------------------------------------------------------------
    def greedy(self) -> Plan:
        rem = self.budget
        used, su, gu = {}, {}, [0.0] * len(self.groups)
        alloc = []
        for p in self.c:
            if self.spec.max_funded_pairs is not None and len(alloc) >= self.spec.max_funded_pairs:
                break
            if p.key in self.spec.blocks:
                amt = self.spec.blocks[p.key]
                if self.block_value(p, amt) <= 0 or amt > self.room(p, used, su, gu, rem) + TOL:
                    continue
            else:
                amt = money(self.room(p, used, su, gu, rem))
                if amt <= 0:
                    continue
            alloc.append((p.scope_id, p.ad_id, amt))
            used[p.key] = amt
            su[p.scope_id] = su.get(p.scope_id, 0.0) + amt
            for i, (g, _) in enumerate(self.groups):
                if p.ad_id in g:
                    gu[i] += amt
            rem -= amt
        ok, val, why = self.evaluate(alloc)
        assert ok, why
        return Plan("greedy_efficiency", alloc, val, round(self.budget - sum(a[2] for a in alloc), 2))

    def milp(self) -> Plan:
        try:
            import numpy as np
            from scipy.optimize import Bounds, LinearConstraint, milp
        except ImportError:
            return Plan("milp", [], -INF, self.budget, note="scipy unavailable; exact search skipped")
        n = len(self.c)
        if n == 0:
            return Plan("milp", [], 0.0, self.budget, proven_optimal=True)
        big = self.budget
        # variables: x_0..x_{n-1} dollars, y_0..y_{n-1} binary "funded"
        cost = np.zeros(2 * n)
        integrality = np.zeros(2 * n)
        lb, ub = np.zeros(2 * n), np.zeros(2 * n)
        rows, lo, hi = [], [], []
        for i, p in enumerate(self.c):
            integrality[n + i] = 1
            ub[n + i] = 1
            if p.key in self.spec.blocks:
                amt = self.spec.blocks[p.key]
                ub[i] = amt
                cost[n + i] = -self.block_value(p, amt)
                r = np.zeros(2 * n); r[i] = 1; r[n + i] = -amt          # x = amt * y
                rows.append(r); lo.append(0); hi.append(0)
            else:
                ub[i] = min(self.pair_cap[p.key], self.scope_cap[p.scope_id], big)
                cost[i] = -p.efficiency
                r = np.zeros(2 * n); r[i] = 1; r[n + i] = -ub[i]         # x <= cap * y
                rows.append(r); lo.append(-np.inf); hi.append(0)
        r = np.zeros(2 * n); r[:n] = 1
        rows.append(r); lo.append(0); hi.append(self.budget)
        for s, cap in self.scope_cap.items():
            if cap < INF:
                r = np.zeros(2 * n)
                for i, p in enumerate(self.c):
                    if p.scope_id == s:
                        r[i] = 1
                rows.append(r); lo.append(0); hi.append(cap)
        for g, cap in self.groups:
            r = np.zeros(2 * n)
            for i, p in enumerate(self.c):
                if p.ad_id in g:
                    r[i] = 1
            rows.append(r); lo.append(0); hi.append(cap)
        if self.spec.max_funded_pairs is not None:
            r = np.zeros(2 * n); r[n:] = 1
            rows.append(r); lo.append(0); hi.append(self.spec.max_funded_pairs)
        res = milp(cost, constraints=LinearConstraint(np.array(rows), lo, hi),
                   integrality=integrality, bounds=Bounds(lb, ub), options={"time_limit": 10})
        if res.x is None:
            return Plan("milp", [], -INF, self.budget, note=f"solver: {res.message}")
        alloc = []
        for i, p in enumerate(self.c):
            x = res.x[i]
            if x > 0.005:
                amt = self.spec.blocks.get(p.key) or money(x + 1e-7)
                alloc.append((p.scope_id, p.ad_id, amt))
        ok, val, why = self.evaluate(alloc)
        if not ok:
            return Plan("milp", alloc, -INF, self.budget, note=f"rounded solution infeasible: {why}")
        return Plan("milp", alloc, val, round(self.budget - sum(a[2] for a in alloc), 2),
                    proven_optimal=(res.status == 0), note=str(res.message))

    def best_single(self) -> Plan:
        best = Plan("best_single_pair", [], 0.0, self.budget)
        for p in self.c:
            amt = self.spec.blocks.get(p.key) or money(min(self.pair_cap[p.key], self.scope_cap[p.scope_id], self.budget,
                                                           *[cap for g, cap in self.groups if p.ad_id in g]))
            ok, val, _ = self.evaluate([(p.scope_id, p.ad_id, amt)]) if amt > 0 else (False, 0, "")
            if ok and val > best.objective_value:
                best = Plan("best_single_pair", [(p.scope_id, p.ad_id, amt)], val, round(self.budget - amt, 2))
        return best

    def proportional(self) -> Plan:
        div = [p for p in self.c if p.key not in self.spec.blocks]
        tot = sum(p.efficiency for p in div)
        alloc, su, gu = [], {}, [0.0] * len(self.groups)
        for p in div:
            if tot <= 0:
                break
            amt = money(min(self.budget * p.efficiency / tot, self.room(p, {}, su, gu, INF)))
            if amt > 0:
                alloc.append((p.scope_id, p.ad_id, amt))
                su[p.scope_id] = su.get(p.scope_id, 0.0) + amt
                for i, (g, _) in enumerate(self.groups):
                    if p.ad_id in g:
                        gu[i] += amt
        if self.spec.max_funded_pairs is not None:
            alloc = alloc[: self.spec.max_funded_pairs]
        ok, val, why = self.evaluate(alloc)
        return Plan("proportional", alloc if ok else [], val if ok else 0.0,
                    round(self.budget - (sum(a[2] for a in alloc) if ok else 0), 2), note="" if ok else why)


def allocate(pairs: list[PairMetrics], budget: float, spec: Spec | None = None) -> dict[str, Any]:
    spec = spec or Spec()
    rollout_budget = max(0.0, budget - spec.reserve_usd)
    cands, blocked = candidates(pairs, spec)
    prob = Problem(cands, spec, rollout_budget)
    greedy = prob.greedy()
    exact = prob.milp()
    plans = [greedy, exact, prob.best_single(), prob.proportional()]
    chosen = greedy
    if exact.objective_value > greedy.objective_value + 1e-6:
        chosen = exact
    proven = exact.proven_optimal and abs(exact.objective_value - chosen.objective_value) <= 1e-6
    unalloc = round(budget - sum(a[2] for a in chosen.allocations), 2)
    return {
        "chosen": chosen,
        "unallocated": unalloc,
        "strategies": [p.as_dict() for p in plans],
        "candidates": [f"{p.scope_id}|{p.ad_id}" for p in cands],
        "blocked": blocked,
        "proven_optimal": proven,
        "optimality_claim": ("matches the exact MILP optimum of the constant-rate model" if proven
                             else "best found; optimality not proven"),
        "problem": prob,
    }
