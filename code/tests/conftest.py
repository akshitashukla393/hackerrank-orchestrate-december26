"""Synthetic dataset fixtures with the real table schemas (read from the kickoff DBs)."""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
REAL = HERE.parent.parent / "dataset"

from agent.data import DB_FILES, Dataset  # noqa: E402


def _schema(name: str) -> str:
    con = sqlite3.connect(f"file:{REAL / (name + '.sqlite')}?mode=ro", uri=True)
    try:
        return con.execute("select sql from sqlite_master where type='table'").fetchone()[0]
    finally:
        con.close()


class Builder:
    """Tiny builder: one case, scopes, ads, deliveries and reports."""

    def __init__(self, root: Path):
        self.root = root
        (root / "campaign_briefs").mkdir(parents=True)
        (root / "campaign_briefs" / "x.md").write_text("# X\n\n- **Campaign ID** `campaign_x`\n", encoding="utf-8")
        self.rows: dict[str, list[dict]] = {n: [] for n in DB_FILES}
        self.n = 0

    def _id(self, p: str) -> str:
        self.n += 1
        return f"{p}_{self.n}"

    def scope(self, sid, eligible=1, cap=100.0, case="case_t", **kw):
        self.rows["case_scopes"].append(dict(scope_id=sid, case_id=case, country="US", region=kw.get("region", sid),
                                             audience="aud", platform="Facebook", channel="facebook_feed",
                                             device="mobile", os="iOS", language="en-US", age_band="18+",
                                             eligible=eligible, max_spend_usd=cap))

    def ad(self, aid, source="campaign", copy="copy", cta="Buy", media=""):
        self.rows["ads"].append(dict(ad_id=aid, campaign_id="campaign_x", ad_copy=copy, cta=cta, media_path=media,
                                     ad_source=source, brand="X"))

    def delivery(self, did, sid, aid, spend=100.0, date="2026-01-01"):
        self.rows["delivery_report"].append(dict(delivery_id=did, scope_id=sid, delivery_date=date, impressions=1000,
                                                 clicks=50, interactions=60, video_starts=None, spend_usd=spend, ad_id=aid))

    def outcome(self, did, count, reported="2026-01-05", event="sale", stage="outcome", settles=None, definition=None):
        self.rows["outcome_reports"].append(dict(report_id=self._id("outcome-report"), delivery_id=did, event=event,
                                                 stage=stage, count=count, reported_on=reported, settles_on=settles,
                                                 measurement_definition=definition))

    def secondary(self, did, num, den, reported="2026-01-09", settles=None, metric="ret_rate", window=3):
        self.rows["secondary_reports"].append(dict(report_id=self._id("secondary-report"), delivery_id=did, metric=metric,
                                                   numerator=num, denominator=den, window_days=window,
                                                   reported_on=reported, settles_on=settles))

    def limit(self, sid, aid, usd, effective, reported=None, reason="limit", capacity=None):
        self.rows["ad_limits"].append(dict(limit_id=self._id("ad-limit"), scope_id=sid, ad_id=aid, max_spend_usd=usd,
                                           remaining_capacity=capacity, effective_on=effective,
                                           reported_on=reported or effective, reason=reason))

    def build(self) -> Dataset:
        for name in DB_FILES:
            con = sqlite3.connect(self.root / f"{name}.sqlite")
            con.execute(_schema(name))
            for r in self.rows[name]:
                cols = ",".join(r)
                con.execute(f'insert into "{name}" ({cols}) values ({",".join("?" * len(r))})', list(r.values()))
            con.commit()
            con.close()
        return Dataset(self.root)


@pytest.fixture
def builder(tmp_path):
    return Builder(tmp_path / "ds")


def request(**kw) -> dict:
    base = dict(case_id="case_t", campaign_id="campaign_x", question="Allocate the budget.", as_of="2026-01-10",
                decision_deadline="2026-01-12", budget_usd="150", objective="cost_per_outcome", success_event="sale",
                outcome_value_usd="", incentive_cost_usd="", secondary_metric="ret_rate",
                secondary_operator="<=", secondary_limit_pct="10")
    base.update(kw)
    return base
