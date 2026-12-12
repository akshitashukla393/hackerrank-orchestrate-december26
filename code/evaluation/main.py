"""Evaluator CLI: checks every output row against the source data and writes markdown reports.

    python3 code/evaluation/main.py                                   # output.csv vs marketing_requests.csv
    python3 code/evaluation/main.py --requests dataset/sample_marketing_requests.csv \\
        --output /tmp/sample.csv --compare dataset/sample_output.csv
    python3 code/evaluation/main.py --self-check-gold                 # evaluate the worked samples themselves
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODE = HERE.parent
ROOT = CODE.parent
sys.path.insert(0, str(CODE))

from agent.data import Dataset  # noqa: E402
from agent.trace import read_trace  # noqa: E402
from evaluation.checks import FAIL, INFO, PASS, WARN, SourceIndex, check_case  # noqa: E402
from evaluation.compare import compare_case  # noqa: E402


def load_rows(path: str) -> dict[str, dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return {r["case_id"]: r for r in csv.DictReader(f)}


def evaluate(ds, reqs, rows, trace_dir: Path | None):
    idx = SourceIndex(ds)
    out = []
    for req in reqs:
        row = rows.get(req["case_id"])
        if row is None:
            from evaluation.checks import CaseVerdict
            v = CaseVerdict(req["case_id"])
            v.add("row present", "Format", FAIL, "no output row for this case")
            out.append(v)
            continue
        tr = None
        if trace_dir is not None and (trace_dir / f"{req['case_id']}.jsonl").exists():
            tr = read_trace(trace_dir / f"{req['case_id']}.jsonl")
        out.append(check_case(ds, idx, req, row, tr))
    return out


def write_report(verdicts, reqs, path: Path, title: str, meta: dict, extra_rows: list[str]):
    by = Counter(v.verdict for v in verdicts)
    cat = Counter()
    fails = Counter()
    for v in verdicts:
        for c in v.checks:
            cat[(c.category, c.status)] += 1
            if c.status in (FAIL, WARN):
                fails[(c.status, c.name)] += 1
    L = [f"# {title}", ""]
    for k, val in meta.items():
        L.append(f"- **{k}**: {val}")
    L += ["", "## Summary", "", f"| Verdict | Cases |", "| --- | ---: |"]
    for k in ("PASS", "PARTIAL", "FAIL"):
        L.append(f"| {k} | {by.get(k, 0)} |")
    L += ["", "| Category | pass | warn | fail | info |", "| --- | ---: | ---: | ---: | ---: |"]
    for c in ("Format", "Evidence", "Reasoning", "Decision"):
        L.append(f"| {c} | " + " | ".join(str(cat.get((c, s), 0)) for s in (PASS, WARN, FAIL, INFO)) + " |")
    if fails:
        L += ["", "### Most frequent issues", "", "| Status | Check | Cases |", "| --- | --- | ---: |"]
        for (s, n), cnt in fails.most_common(12):
            L.append(f"| {s} | {n} | {cnt} |")
    L += extra_rows
    L += ["", "## Verdict per case", "",
          "Checks: Evidence (sources exist, cutoff, case scope, trace retrieval), Reasoning (metrics recomputed, "
          "comparisons, creative references), Decision (eligibility, caps, budget, objective).", "",
          "| case_id | Verdict | pass/warn/fail | Reason | Relevant trace steps |", "| --- | --- | --- | --- | --- |"]
    for v in verdicts:
        c = v.counts()
        steps = ", ".join(v.trace_steps[:6]) or "-"
        L.append(f"| {v.case_id} | {v.verdict} | {c[PASS]}/{c[WARN]}/{c[FAIL]} | {_md(v.reason())} | {_md(steps)} |")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


def _md(s: str) -> str:
    return s.replace("|", "\\|").replace("\n", " ")


def write_comparison(comps, verdicts_mine, verdicts_gold, path: Path, meta: dict):
    cats = Counter()
    for cc in comps:
        for r in cc.results:
            if not r.match:
                cats[r.category or "other"] += 1
    n = len(comps)
    alloc_ok = sum(next(r.match for r in cc.results if r.field == "allocations") for cc in comps)
    un_ok = sum(next(r.match for r in cc.results if r.field == "unallocated_budget_usd") for cc in comps)
    shared = [r for cc in comps for r in cc.results if r.field == "decision metrics (shared pairs)"]
    ok_pairs = sum(int(r.detail.split("/")[0]) for r in shared)
    tot_pairs = sum(int(r.detail.split("/")[1].split()[0]) for r in shared)
    L = ["# Sample validation: agent vs worked plans", ""]
    for k, val in meta.items():
        L.append(f"- **{k}**: {val}")
    L += ["", "## Headline", "",
          f"- Allocations identical (ad, scope, USD): **{alloc_ok}/{n}**",
          f"- Unallocated budget identical: **{un_ok}/{n}**",
          f"- Decision-metric pairs identical on value, status and meets_limit (pairs both report): **{ok_pairs}/{tot_pairs}**",
          f"- Evaluator verdicts on agent rows: {dict(Counter(v.verdict for v in verdicts_mine))}",
          f"- Evaluator verdicts on the gold rows themselves (evaluator self-check): {dict(Counter(v.verdict for v in verdicts_gold))}",
          "", "## Mismatch categories", "", "| Category | Count | Meaning |", "| --- | ---: | --- |"]
    meaning = {"decision": "allocation or unallocated amount differs", "metric": "a reported metric value/status differs",
               "coverage": "one side reports a pair or comparison the other omits",
               "llm_stage": "proposed tests / creative recommendations: produced by the LLM stage (not run)",
               "citations": "gold cites ids the agent does not", "wording": "free-text list wording differs",
               "comparison": "comparison arms differ", "creative": "creative base ad differs", "cosmetic": "ordering only"}
    for k, cnt in cats.most_common():
        L.append(f"| {k} | {cnt} | {meaning.get(k, '')} |")
    L += ["", "## Gold rows flagged by the evaluator", "",
          "The evaluator is also run on the worked samples. Any non-PASS verdict there is either an evaluator rule that is "
          "stricter than the sample author, or a sample that uses a different convention; each is listed so the rule can be judged.", ""]
    for v in verdicts_gold:
        if v.verdict != "PASS":
            L.append(f"- **{v.case_id}** {v.verdict}: {_md(v.reason())}")
    L += ["", "## Field-by-field results per case", ""]
    for cc in comps:
        bad = [r for r in cc.results if not r.match]
        L.append(f"### {cc.case_id} — {'all compared fields match' if not bad else f'{len(bad)} mismatch(es)'}")
        L.append("")
        L.append("| Field | Match | Detail | Explanation |")
        L.append("| --- | --- | --- | --- |")
        for r in cc.results:
            L.append(f"| {_md(r.field)} | {'yes' if r.match else 'NO'} | {_md(r.detail)[:220]} | {_md(r.explanation)[:260]} |")
        L.append("")
    path.write_text("\n".join(L) + "\n", encoding="utf-8")
    return cats


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dataset", default=str(ROOT / "dataset"))
    ap.add_argument("--requests", default=None)
    ap.add_argument("--output", default=str(ROOT / "output.csv"))
    ap.add_argument("--traces", default=str(CODE / "traces"))
    ap.add_argument("--report", default=str(HERE / "evaluation.md"))
    ap.add_argument("--compare", default=None, help="gold CSV (sample_output.csv) for field-by-field comparison")
    ap.add_argument("--compare-report", default=str(HERE / "sample_validation.md"))
    ap.add_argument("--self-check-gold", action="store_true", help="evaluate dataset/sample_output.csv itself")
    ap.add_argument("--title", default="Evaluation report")
    ap.add_argument("--note", default="")
    args = ap.parse_args(argv)

    ds = Dataset(args.dataset)
    req_path = args.requests or str(Path(args.dataset) / "marketing_requests.csv")
    reqs = ds.load_requests(req_path)
    if args.self_check_gold:
        args.output = str(Path(args.dataset) / "sample_output.csv")
        reqs = ds.load_requests(Path(args.dataset) / "sample_marketing_requests.csv")
    rows = load_rows(args.output)
    trace_dir = Path(args.traces) if args.traces and Path(args.traces).exists() else None
    if args.self_check_gold:
        trace_dir = None
    verdicts = evaluate(ds, reqs, rows, trace_dir)

    manifest = {}
    if trace_dir and (trace_dir / "run_manifest.json").exists():
        manifest = json.loads((trace_dir / "run_manifest.json").read_text())
    missing = [r["case_id"] for r in reqs if r["case_id"] not in rows]
    extra = sorted(set(rows) - {r["case_id"] for r in reqs})
    meta = {"generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "requests": Path(req_path).name if not args.self_check_gold else "sample_marketing_requests.csv",
            "output evaluated": Path(args.output).name, "rows": f"{len(rows)} (missing {len(missing)}, extra {len(extra)})",
            "traces": f"{trace_dir.name if trace_dir else 'not used'}"
                      + (f", run {manifest.get('run_id')}, llm_enabled={manifest.get('llm_enabled')}" if manifest else ""),
            "evaluator": "deterministic re-derivation from dataset (no model calls)"}
    if args.note:
        meta["note"] = args.note
    extra_rows = []
    gold_verdicts = []
    if args.compare:
        gold = load_rows(args.compare)
        greqs = [r for r in reqs if r["case_id"] in gold]
        comps = [compare_case(ds, r, rows[r["case_id"]], gold[r["case_id"]]) for r in greqs if r["case_id"] in rows]
        gold_verdicts = evaluate(ds, greqs, gold, None)
        cats = write_comparison(comps, [v for v in verdicts if v.case_id in gold], gold_verdicts,
                                Path(args.compare_report), meta)
        extra_rows = ["", f"Sample comparison written to `{Path(args.compare_report).name}` "
                          f"(mismatch categories: {dict(cats)})."]
    write_report(verdicts, reqs, Path(args.report), args.title, meta, extra_rows)
    print(f"{len(verdicts)} verdicts: {dict(Counter(v.verdict for v in verdicts))} -> {args.report}")
    if gold_verdicts:
        print(f"gold self-check: {dict(Counter(v.verdict for v in gold_verdicts))} -> {args.compare_report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
