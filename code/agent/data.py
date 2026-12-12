"""Read-only access to the kickoff dataset with cutoff-aware record selection.

Every accessor takes the request's ``as_of`` date and never returns a record
published after it. Each selected record carries an explicit evidence status:

    confirmed    settled count visible at the cutoff
    pending      a report exists but its value is still expected (settles later)
    incomplete   a value exists but covers only part of its window / is under review
    unavailable  nothing usable at the cutoff (no report, zero denominator, ...)
    invalid      a record that must not be used (wrong event, placeholder, ...)

Missing evidence is never coerced to zero.
"""
from __future__ import annotations

import csv
import hashlib
import sqlite3
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from typing import Any

CONFIRMED, PENDING, INCOMPLETE, UNAVAILABLE, INVALID = (
    "confirmed", "pending", "incomplete", "unavailable", "invalid")

# Phrases in measurement definitions that mean a count is not a settled outcome.
_INCOMPLETE_MARKERS = ("still open", "incomplete", "partial export", "partial window", "not final")
# Snapshots that are not a valid basis for the qualifying outcome; an earlier valid one is used.
_INVALID_MARKERS = ("dashboard", "placeholder", "rolling", "includes repeated", "peer exercise")

DB_FILES = ["case_scopes", "ad_limits", "ads", "delivery_report", "outcome_reports",
            "secondary_reports", "ab_tests", "video_segment_metrics"]


def d(s: str | None) -> date | None:
    return date.fromisoformat(s) if s else None


def _rows(path: Path, table: str) -> list[dict[str, Any]]:
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in con.execute(f'SELECT * FROM "{table}"')]
    finally:
        con.close()


@dataclass
class Record:
    """A selected evidence record plus its status and why."""
    source_id: str | None
    status: str
    value: Any = None
    note: str = ""
    raw: dict | None = None
    hidden_future: list[str] = field(default_factory=list)  # ids published after as_of


class Dataset:
    def __init__(self, root: str | Path):
        self.root = Path(root)
        t = {name: _rows(self.root / f"{name}.sqlite", name) for name in DB_FILES}
        self.scopes = {r["scope_id"]: r for r in t["case_scopes"]}
        self.ads = {r["ad_id"]: r for r in t["ads"]}
        self.deliveries = {r["delivery_id"]: r for r in t["delivery_report"]}
        self._by_case: dict[str, list[dict]] = {}
        for r in t["case_scopes"]:
            if r["case_id"]:
                self._by_case.setdefault(r["case_id"], []).append(r)
        self._del_by_scope: dict[str, list[dict]] = {}
        self._del_by_ad: dict[str, list[dict]] = {}
        for r in t["delivery_report"]:
            self._del_by_scope.setdefault(r["scope_id"], []).append(r)
            self._del_by_ad.setdefault(r["ad_id"], []).append(r)
        self._out: dict[str, list[dict]] = {}
        for r in t["outcome_reports"]:
            self._out.setdefault(r["delivery_id"], []).append(r)
        self._sec: dict[str, list[dict]] = {}
        for r in t["secondary_reports"]:
            self._sec.setdefault(r["delivery_id"], []).append(r)
        self._limits: dict[tuple[str, str], list[dict]] = {}
        self._limits_by_scope: dict[str, list[dict]] = {}
        for r in t["ad_limits"]:
            self._limits.setdefault((r["scope_id"], r["ad_id"]), []).append(r)
            self._limits_by_scope.setdefault(r["scope_id"], []).append(r)
        self._ab_by_delivery: dict[str, list[dict]] = {}
        self._ab: dict[str, list[dict]] = {}
        for r in t["ab_tests"]:
            self._ab.setdefault(r["comparison_id"], []).append(r)
            self._ab_by_delivery.setdefault(r["delivery_id"], []).append(r)
        self._seg: dict[str, list[dict]] = {}
        for r in t["video_segment_metrics"]:
            self._seg.setdefault(r["delivery_id"], []).append(r)
        for v in self._seg.values():
            v.sort(key=lambda r: r["segment_start_ms"])
        self.briefs = {}
        for p in sorted((self.root / "campaign_briefs").glob("*.md")):
            text = p.read_text(encoding="utf-8")
            for line in text.splitlines():
                if "Campaign ID" in line and "`" in line:
                    self.briefs[line.split("`")[1]] = {"path": str(p.relative_to(self.root)), "text": text}
                    break

    # ---- requests ---------------------------------------------------------
    @staticmethod
    def load_requests(path: str | Path) -> list[dict]:
        with open(path, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    def fingerprint(self) -> dict[str, str]:
        out = {}
        for p in sorted(self.root.rglob("*")):
            if p.is_file() and p.suffix in (".sqlite", ".csv", ".md"):
                out[str(p.relative_to(self.root))] = hashlib.sha256(p.read_bytes()).hexdigest()[:16]
        return out

    # ---- scopes & deliveries ---------------------------------------------
    def case_scopes(self, case_id: str) -> list[dict]:
        return list(self._by_case.get(case_id, []))

    def scope_deliveries(self, scope_id: str, as_of: str) -> list[dict]:
        return [r for r in self._del_by_scope.get(scope_id, []) if r["delivery_date"] <= as_of]

    def ad_deliveries(self, ad_id: str, as_of: str) -> list[dict]:
        return [r for r in self._del_by_ad.get(ad_id, []) if r["delivery_date"] <= as_of]

    def campaign_ads(self, campaign_id: str) -> list[dict]:
        return [a for a in self.ads.values() if a["campaign_id"] == campaign_id]

    # ---- outcomes ----------------------------------------------------------
    def all_outcome_rows(self, delivery_id: str, as_of: str) -> list[dict]:
        return sorted((r for r in self._out.get(delivery_id, []) if r["reported_on"] <= as_of),
                      key=lambda r: (r["reported_on"], r["report_id"]))

    def outcome(self, delivery_id: str, event: str, as_of: str) -> Record:
        """Latest visible qualifying-outcome snapshot for ``event``."""
        rows = [r for r in self._out.get(delivery_id, []) if r["event"] == event]
        future = [r["report_id"] for r in rows if r["reported_on"] > as_of]
        vis = sorted((r for r in rows if r["reported_on"] <= as_of),
                     key=lambda r: (r["reported_on"], r["report_id"]))
        if not vis:
            return Record(None, UNAVAILABLE, None, "no qualifying-outcome report visible at cutoff",
                          hidden_future=future)
        skipped = []
        while vis:
            md = (vis[-1]["measurement_definition"] or "").lower()
            if vis[-1]["stage"] == "outcome" and not any(m in md for m in _INVALID_MARKERS):
                break
            skipped.append(vis.pop()["report_id"])
        if not vis:
            return Record(None, INVALID, None, f"only invalid snapshots visible: {skipped}", hidden_future=future)
        r = vis[-1]
        md = (r["measurement_definition"] or "").lower()
        if r["count"] is None:
            note = f"pending; settles {r['settles_on']}" if r["settles_on"] else "count missing"
            return Record(r["report_id"], PENDING if r["settles_on"] else UNAVAILABLE, None, note, r, future)
        if any(m in md for m in _INCOMPLETE_MARKERS):
            return Record(r["report_id"], INCOMPLETE, r["count"], f"definition: {r['measurement_definition']}", r, future)
        note = f"skipped invalid later snapshots {skipped}" if skipped else ""
        return Record(r["report_id"], CONFIRMED, r["count"], note, r, future)

    # ---- secondary ---------------------------------------------------------
    def secondary(self, delivery_id: str, metric: str, as_of: str) -> Record:
        rows = [r for r in self._sec.get(delivery_id, []) if r["metric"] == metric]
        future = [r["report_id"] for r in rows if r["reported_on"] > as_of]
        vis = sorted((r for r in rows if r["reported_on"] <= as_of),
                     key=lambda r: (r["reported_on"], r["report_id"]))
        if not vis:
            return Record(None, UNAVAILABLE, None, "no secondary report visible at cutoff", hidden_future=future)
        r = vis[-1]
        if r["numerator"] is None:
            if r["settles_on"]:
                return Record(r["report_id"], PENDING, None, f"pending; settles {r['settles_on']}", r, future)
            return Record(r["report_id"], UNAVAILABLE, None, "numerator missing", r, future)
        if not r["denominator"]:
            return Record(r["report_id"], UNAVAILABLE, None, "zero denominator", r, future)
        dl = self.deliveries.get(delivery_id)
        if dl and r["window_days"] and d(r["reported_on"]) < d(dl["delivery_date"]) + timedelta(days=r["window_days"]):
            return Record(r["report_id"], INCOMPLETE, 100.0 * r["numerator"] / r["denominator"],
                          "review window not complete at report date", r, future)
        return Record(r["report_id"], CONFIRMED, 100.0 * r["numerator"] / r["denominator"], "", r, future)

    # ---- limits ------------------------------------------------------------
    def limit_versions(self, scope_id: str, ad_id: str) -> list[dict]:
        return sorted(self._limits.get((scope_id, ad_id), []),
                      key=lambda r: (r["effective_on"], r["reported_on"], r["limit_id"]))

    def ad_limit(self, scope_id: str, ad_id: str, as_of: str) -> Record:
        """Limit in force at the cutoff: latest version reported AND effective by ``as_of``."""
        vers = self.limit_versions(scope_id, ad_id)
        if not vers:
            return Record(None, UNAVAILABLE, None, "no ad-specific limit")
        future = [r["limit_id"] for r in vers if r["reported_on"] > as_of or r["effective_on"] > as_of]
        live = [r for r in vers if r["reported_on"] <= as_of and r["effective_on"] <= as_of]
        if not live:
            return Record(None, UNAVAILABLE, None, "only future limit versions exist", hidden_future=future)
        r = live[-1]
        return Record(r["limit_id"], CONFIRMED, r["max_spend_usd"], r["reason"], r, future)

    def scope_limits(self, scope_id: str) -> list[dict]:
        return list(self._limits_by_scope.get(scope_id, []))

    # ---- comparisons & video ------------------------------------------------
    def comparisons_for(self, delivery_ids: list[str], as_of: str) -> dict[str, list[dict]]:
        out: dict[str, list[dict]] = {}
        for did in delivery_ids:
            for r in self._ab_by_delivery.get(did, []):
                if r["reported_on"] <= as_of:
                    out.setdefault(r["comparison_id"], [])
        for cid in out:
            out[cid] = [r for r in self._ab[cid] if r["reported_on"] <= as_of]
        return out

    def segments(self, delivery_id: str, as_of: str) -> list[dict]:
        return [r for r in self._seg.get(delivery_id, []) if r["reported_on"] <= as_of]
