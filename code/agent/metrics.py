"""Deterministic metric calculation for every (scope, ad) pair in a case.

Nothing here calls a model. Values that cannot be established are ``None`` with
an explicit status; they are never treated as zero.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any

from .data import (CONFIRMED, INCOMPLETE, INVALID, PENDING, UNAVAILABLE, Dataset, Record)

EPS = 1e-9
OUTPUT_STATUS = {CONFIRMED: "confirmed", PENDING: "pending", INCOMPLETE: "partial_window",
                 UNAVAILABLE: "unavailable", INVALID: "unavailable"}


def meets(value: float | None, op: str, limit: float) -> bool | None:
    if value is None:
        return None
    if op == "<=":
        return value <= limit + EPS
    if op == ">=":
        return value >= limit - EPS
    if op == "<":
        return value < limit - EPS
    if op == ">":
        return value > limit + EPS
    raise ValueError(f"unknown operator {op!r}")


def combine_status(statuses: list[str]) -> str:
    for s in (INVALID, UNAVAILABLE, PENDING, INCOMPLETE):
        if s in statuses:
            return s
    return CONFIRMED


@dataclass
class PairMetrics:
    scope_id: str
    ad_id: str
    eligible: bool
    scope_cap: float | None
    ad_source: str
    delivery_ids: list[str]
    spend_usd: float
    clicks: int
    impressions: int
    outcomes: int | None
    outcome_status: str
    outcome_refs: list[str]
    sec_numerator: int | None
    sec_denominator: int | None
    sec_value: float | None
    sec_status: str
    sec_refs: list[str]
    meets_limit: bool | None
    primary_name: str
    primary_value: float | None
    primary_status: str
    efficiency: float | None          # objective units per USD (higher is better)
    ad_limit: float | None
    ad_limit_ref: str | None
    ad_limit_reason: str
    unit_value: float | None = None   # contribution per outcome when objective is net_value
    notes: list[str] = field(default_factory=list)
    hidden_future: list[str] = field(default_factory=list)

    @property
    def key(self) -> tuple[str, str]:
        return (self.scope_id, self.ad_id)

    def fundable_reason(self) -> str | None:
        """None if the pair can receive money; otherwise the blocking reason."""
        if self.ad_source != "campaign":
            return "peer ad (benchmark only)"
        if not self.eligible:
            return "scope not eligible for this client"
        if self.scope_cap is not None and self.scope_cap <= 0:
            return "scope cap is $0"
        if self.ad_limit is not None and self.ad_limit <= 0:
            return f"ad limit {self.ad_limit_ref} is $0"
        if self.outcome_status != CONFIRMED:
            return f"primary outcome {self.outcome_status}"
        if self.primary_value is None or self.efficiency is None:
            return "primary metric undefined (e.g. zero outcomes or no unit value)"
        if self.sec_status != CONFIRMED:
            return f"secondary metric {self.sec_status}"
        if self.meets_limit is not True:
            return "secondary limit not met"
        if self.efficiency <= 0:
            return "non-positive value per dollar"
        return None

    def as_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["fundable_reason"] = self.fundable_reason()
        return d


def _f(x: Any) -> float | None:
    if x in (None, ""):
        return None
    return float(x)


def case_pairs(ds: Dataset, req: dict, unit_values: dict[str, float] | None = None) -> list[PairMetrics]:
    """Build metrics for every (scope, ad) delivered in the case's scopes by ``as_of``."""
    as_of = req["as_of"]
    objective = req["objective"]
    op = req["secondary_operator"]
    limit = float(req["secondary_limit_pct"])
    default_value = _f(req.get("outcome_value_usd"))
    incentive = _f(req.get("incentive_cost_usd")) or 0.0
    unit_values = unit_values or {}
    pairs: list[PairMetrics] = []
    for sc in ds.case_scopes(req["case_id"]):
        by_ad: dict[str, list[dict]] = {}
        for dl in ds.scope_deliveries(sc["scope_id"], as_of):
            by_ad.setdefault(dl["ad_id"], []).append(dl)
        for ad_id, dls in sorted(by_ad.items()):
            dls.sort(key=lambda r: r["delivery_id"])
            ad = ds.ads.get(ad_id, {})
            outs: list[Record] = [ds.outcome(x["delivery_id"], req["success_event"], as_of) for x in dls]
            secs: list[Record] = [ds.secondary(x["delivery_id"], req["secondary_metric"], as_of) for x in dls]
            o_status = combine_status([r.status for r in outs])
            s_status = combine_status([r.status for r in secs])
            outcomes = sum(r.value for r in outs) if o_status in (CONFIRMED, INCOMPLETE) else None
            spend = float(sum(x["spend_usd"] for x in dls))
            num = den = sec_val = None
            if s_status in (CONFIRMED, INCOMPLETE):
                num = sum(r.raw["numerator"] for r in secs)
                den = sum(r.raw["denominator"] for r in secs)
                sec_val = 100.0 * num / den if den else None
                if sec_val is None:
                    s_status = UNAVAILABLE
            lim = ds.ad_limit(sc["scope_id"], ad_id, as_of)
            uv = unit_values.get(ad_id, default_value)
            pv = eff = None
            pname = objective
            if outcomes is not None:
                if objective == "cost_per_outcome":
                    if outcomes > 0:
                        pv, eff = spend / outcomes, outcomes / spend if spend else None
                elif objective == "max_confirmed_outcomes":
                    pv = float(outcomes)
                    eff = outcomes / spend if spend else None
                elif objective == "net_value":
                    if uv is not None:
                        pv = outcomes * (uv - incentive) - spend
                        eff = pv / spend if spend else None
                else:
                    raise ValueError(f"unknown objective {objective}")
            p_status = o_status if pv is not None else (UNAVAILABLE if o_status == CONFIRMED else o_status)
            notes = [r.note for r in outs + secs if r.note]
            pairs.append(PairMetrics(
                scope_id=sc["scope_id"], ad_id=ad_id, eligible=bool(sc["eligible"]),
                scope_cap=sc["max_spend_usd"], ad_source=ad.get("ad_source", "unknown"),
                delivery_ids=[x["delivery_id"] for x in dls], spend_usd=spend,
                clicks=sum(x["clicks"] for x in dls), impressions=sum(x["impressions"] for x in dls),
                outcomes=outcomes, outcome_status=o_status,
                outcome_refs=[r.source_id for r in outs if r.source_id],
                sec_numerator=num, sec_denominator=den, sec_value=sec_val, sec_status=s_status,
                sec_refs=[r.source_id for r in secs if r.source_id],
                meets_limit=meets(sec_val, op, limit) if s_status == CONFIRMED else None,
                primary_name=pname, primary_value=pv, primary_status=p_status, efficiency=eff,
                ad_limit=lim.value if lim.status == CONFIRMED else None,
                ad_limit_ref=lim.source_id, ad_limit_reason=lim.note if lim.source_id else "",
                unit_value=uv, notes=notes,
                hidden_future=sorted({h for r in outs + secs for h in r.hidden_future} | set(lim.hidden_future)),
            ))
    return pairs
