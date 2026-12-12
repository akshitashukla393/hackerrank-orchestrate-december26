"""Output contract: column order, compact JSON cells, and structural validation."""
from __future__ import annotations

import csv
import io
import json
from typing import Any

HEADER = ["case_id", "allocations_json", "unallocated_budget_usd", "decision_metrics_json",
          "creative_recommendations_json", "comparisons_json", "evidence_refs_json", "rationale"]
JSON_COLS = [c for c in HEADER if c.endswith("_json")]


def num(x: float | None, nd: int = 2) -> float | int | None:
    """Round for display; whole numbers become ints. ``None`` stays ``None`` (never 0)."""
    if x is None:
        return None
    r = round(float(x), nd)
    return int(r) if r == int(r) else r


def dumps(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def validate_row(row: dict, budget: float) -> list[str]:
    """Structural checks every row must pass before it is written."""
    errs = []
    if list(row.keys()) != HEADER:
        errs.append("column order/header mismatch")
    for c in JSON_COLS:
        try:
            v = json.loads(row[c])
        except (TypeError, json.JSONDecodeError) as e:
            errs.append(f"{c} is not valid JSON: {e}")
            continue
        if not isinstance(v, list) or not all(isinstance(x, dict) for x in v):
            errs.append(f"{c} must be an array of objects")
        if "\n" in row[c]:
            errs.append(f"{c} is not single-line")
    try:
        allocs = json.loads(row["allocations_json"])
        total = sum(float(a["allocation_usd"]) for a in allocs)
        un = float(row["unallocated_budget_usd"])
        if abs(total + un - budget) > 0.011:
            errs.append(f"allocations {total} + unallocated {un} != budget {budget}")
        if un < -0.001:
            errs.append("negative unallocated budget")
        for a in allocs:
            if set(a) < {"ad_variant_id", "scope", "allocation_usd"} or "scope_id" not in a.get("scope", {}):
                errs.append("allocation entry missing required keys")
            if float(a["allocation_usd"]) <= 0:
                errs.append("non-positive allocation")
    except Exception as e:  # noqa: BLE001 - report any structural failure
        errs.append(f"allocation check failed: {e}")
    if not str(row.get("rationale", "")).strip():
        errs.append("empty rationale")
    return errs


def write_csv(rows: list[dict], path: str) -> None:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=HEADER, lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
    w.writeheader()
    for r in rows:
        w.writerow(r)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(buf.getvalue())
