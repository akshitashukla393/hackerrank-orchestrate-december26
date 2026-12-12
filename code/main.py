"""Campaign budget agent: generates output.csv for the marketing requests.

    python3 code/main.py                       # full scored run -> ./output.csv
    python3 code/main.py --requests dataset/sample_marketing_requests.csv --out /tmp/sample.csv
    python3 code/main.py --no-llm              # deterministic only (no API calls)
    python3 code/main.py --estimate            # token/cost estimate, no API calls
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from agent.data import Dataset  # noqa: E402
from agent.output import write_csv  # noqa: E402
from agent.planner import build_row  # noqa: E402
from agent.trace import Tracer  # noqa: E402


def _git_commit() -> str | None:
    try:
        return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True,
                              text=True, timeout=10).stdout.strip() or None
    except Exception:  # noqa: BLE001
        return None


def _prompt_versions() -> dict[str, str]:
    out = {}
    for p in sorted((HERE / "prompts").glob("*")):
        if p.is_file():
            out[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()[:12]
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dataset", default=str(ROOT / "dataset"))
    ap.add_argument("--requests", default=None, help="defaults to <dataset>/marketing_requests.csv")
    ap.add_argument("--out", default=str(ROOT / "output.csv"))
    ap.add_argument("--traces", default=str(HERE / "traces"))
    ap.add_argument("--cases", nargs="*", help="only these case_ids")
    ap.add_argument("--no-llm", action="store_true", help="deterministic plan only (no model calls)")
    ap.add_argument("--estimate", action="store_true", help="estimate tokens/cost and exit")
    ap.add_argument("--workers", type=int, default=int(os.environ.get("AGENT_WORKERS", "4")))
    args = ap.parse_args(argv)

    ds = Dataset(args.dataset)
    req_path = args.requests or str(Path(args.dataset) / "marketing_requests.csv")
    reqs = ds.load_requests(req_path)
    if args.cases:
        want = set(args.cases)
        reqs = [r for r in reqs if r["case_id"] in want]
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    enricher, llm = None, None
    if not args.no_llm or args.estimate:
        from agent.llm import LLM, make_enricher  # imported lazily so --no-llm needs no SDK
        llm = LLM.from_env(dry_run=args.estimate)
        enricher = make_enricher(llm, HERE / "prompts")
    if args.estimate:
        from agent.llm import estimate_run
        print(json.dumps(estimate_run(ds, reqs, llm, HERE / "prompts"), indent=2))
        return 0

    trace_dir = Path(args.traces)
    t0 = time.time()

    def run_one(req: dict):
        tr = Tracer(req["case_id"], run_id)
        try:
            row = build_row(ds, req, tr, enricher)
            err = None
        except Exception as e:  # noqa: BLE001 -- a failure is recorded, never hand-patched
            tr.log("error", "exception", error=repr(e), tb=traceback.format_exc())
            row, err = None, repr(e)
        tr.write(trace_dir)
        return req["case_id"], row, err

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        results = list(pool.map(run_one, reqs))
    rows = [r for _, r, _ in results if r is not None]
    errors = {c: e for c, _, e in results if e}
    order = {r["case_id"]: i for i, r in enumerate(reqs)}
    rows.sort(key=lambda r: order[r["case_id"]])
    write_csv(rows, args.out)

    manifest = {
        "run_id": run_id, "started_utc": run_id, "duration_s": round(time.time() - t0, 2),
        "command": " ".join([Path(sys.executable).name] + sys.argv),
        "requests_file": os.path.relpath(req_path, ROOT), "n_requests": len(reqs), "n_rows": len(rows),
        "errors": errors, "out": os.path.relpath(args.out, ROOT) if args.out.startswith(str(ROOT)) else args.out,
        "llm_enabled": enricher is not None, "llm": llm.describe() if llm else None,
        "usage": llm.ledger.summary() if llm else None,
        "prompt_versions": _prompt_versions(), "git_commit": _git_commit(),
        "python": platform.python_version(), "dataset_sha256_16": ds.fingerprint(),
        "cutoffs": {r["case_id"]: r["as_of"] for r in reqs},
        "config": {"workers": args.workers, "no_llm": args.no_llm},
    }
    trace_dir.mkdir(parents=True, exist_ok=True)
    (trace_dir / "run_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"wrote {len(rows)}/{len(reqs)} rows to {args.out}; errors={len(errors)}; traces in {trace_dir}")
    for c, e in list(errors.items())[:10]:
        print("  ERROR", c, e)
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
