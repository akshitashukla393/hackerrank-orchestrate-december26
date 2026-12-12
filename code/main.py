"""Campaign budget agent: generates output.csv for the marketing requests.

    python3 code/main.py                                   # deterministic run (default: no model calls)
    python3 code/main.py --llm fake                        # offline fake provider (tests / dry runs)
    python3 code/main.py --llm gemini --allow-api          # live Gemini calls (explicit opt-in only)
    python3 code/main.py --estimate                        # offline token/cost estimate, no network
    python3 code/main.py --requests dataset/sample_marketing_requests.csv --out /tmp/sample.csv

Model calls are disabled unless both a provider and --allow-api are given (gemini). Responses are cached in
code/.cache/llm, so re-running the same command after a quota stop resumes: cached cases cost nothing and only
cases that fell back are sent again. Each run records per-case LLM status in traces/run_manifest.json.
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


def _llm_status(tr) -> str:
    """not_needed | ok | cached | fallback:<kind> | disabled -- from the case trace."""
    st = "disabled"
    for e in tr.events:
        if e.get("kind") == "llm" and e.get("name") == "selection":
            st = "selected" if e.get("needed") else "not_needed"
        if e.get("kind") == "llm_call":
            s = e.get("status")
            st = f"fallback:{e.get('error_kind') or 'schema'}" if s in ("fallback", "schema_invalid") else s
        if e.get("kind") == "validation" and e.get("name") == "llm_row_rejected":
            st = "fallback:row_invalid"
    return st


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dataset", default=str(ROOT / "dataset"))
    ap.add_argument("--requests", default=None, help="defaults to <dataset>/marketing_requests.csv")
    ap.add_argument("--out", default=str(ROOT / "output.csv"))
    ap.add_argument("--traces", default=str(HERE / "traces"))
    ap.add_argument("--cases", nargs="*", help="only these case_ids")
    ap.add_argument("--llm", choices=["none", "fake", "gemini"], default=None,
                    help="model provider (default: $LLM_PROVIDER or none)")
    ap.add_argument("--no-llm", action="store_true", help="same as --llm none")
    ap.add_argument("--allow-api", action="store_true", help="required to make live Gemini calls")
    ap.add_argument("--model", default=None, help="Gemini model id (default: $GEMINI_MODEL or gemini-3.1-flash-lite)")
    ap.add_argument("--max-calls", type=int, default=None, help="stop making fresh model calls after N this run")
    ap.add_argument("--cache-dir", default=str(HERE / ".cache" / "llm"))
    ap.add_argument("--llm-scope", choices=["all", "deliverables"], default=os.environ.get("LLM_SCOPE", "all"),
                    help="all: every case whose question needs interpretation; deliverables: only creative/test/"
                         "visual/comparison questions (fewer calls)")
    ap.add_argument("--check-model", action="store_true",
                    help="with --allow-api: one models.get request for the Gemini model (no generation), then exit")
    ap.add_argument("--estimate", action="store_true", help="offline token/cost estimate and exit (no network)")
    ap.add_argument("--estimate-out", default=None, help="also write the estimate JSON here")
    ap.add_argument("--workers", type=int, default=int(os.environ.get("AGENT_WORKERS", "4")))
    args = ap.parse_args(argv)

    ds = Dataset(args.dataset)
    req_path = args.requests or str(Path(args.dataset) / "marketing_requests.csv")
    reqs = ds.load_requests(req_path)
    if args.cases:
        want = set(args.cases)
        reqs = [r for r in reqs if r["case_id"] in want]
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    from agent.enrich import make_enricher, prompt_version
    from agent.llm import LLM
    from agent.llm.control import redact
    pv = prompt_version(HERE / "prompts")
    if args.estimate:
        from agent.estimate import estimate_run
        model = args.model or os.environ.get("GEMINI_MODEL") or "gemini-3.1-flash-lite"
        est = estimate_run(ds, reqs, HERE / "prompts", model, args.llm_scope)
        est["prompt_version"] = pv
        txt = json.dumps(est, indent=2)
        if args.estimate_out:
            Path(args.estimate_out).write_text(txt + "\n", encoding="utf-8")
        print(txt)
        return 0
    if args.check_model:
        if not args.allow_api:
            print("refusing to start: --check-model contacts the Gemini API; pass --allow-api", file=sys.stderr)
            return 2
        from agent.llm.base import ProviderError
        from agent.llm.gemini import GeminiProvider
        model = args.model or os.environ.get("GEMINI_MODEL") or "gemini-3.1-flash-lite"
        try:
            info = GeminiProvider(model).check_model()
            print(redact(json.dumps({"requested_model": model, "available": True, **info}, indent=2, default=str)))
            return 0
        except ProviderError as e:
            print(redact(json.dumps({"requested_model": model, "available": False, "error_kind": e.kind,
                                     "error": e.message}, indent=2)))
            return 3
    provider = "none" if args.no_llm else args.llm
    try:
        llm = LLM.from_config(provider, allow_api=args.allow_api, model=args.model, max_calls=args.max_calls,
                              cache_dir=Path(args.cache_dir), prompt_version=pv)
    except PermissionError as e:
        print(f"refusing to start: {e}", file=sys.stderr)
        return 2
    enricher = make_enricher(llm, HERE / "prompts", Path(args.dataset), HERE / ".cache" / "media", args.llm_scope)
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
        return req["case_id"], row, err, _llm_status(tr)

    # Highest-value cases first, so a quota stop leaves only low-priority cases on deterministic output.
    from agent.enrich import priority
    todo = sorted(reqs, key=priority) if enricher is not None else reqs
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        results = list(pool.map(run_one, todo))
    rows = [r for _, r, _, _ in results if r is not None]
    errors = {c: redact(e) for c, _, e, _ in results if e}
    llm_status = {c: st for c, _, _, st in results}
    order = {r["case_id"]: i for i, r in enumerate(reqs)}
    rows.sort(key=lambda r: order[r["case_id"]])
    write_csv(rows, args.out)

    manifest = {
        "run_id": run_id, "started_utc": run_id, "duration_s": round(time.time() - t0, 2),
        "command": " ".join([Path(sys.executable).name] + sys.argv),
        "requests_file": os.path.relpath(req_path, ROOT), "n_requests": len(reqs), "n_rows": len(rows),
        "errors": errors, "out": os.path.relpath(args.out, ROOT) if args.out.startswith(str(ROOT)) else args.out,
        "llm_enabled": enricher is not None, "llm": llm.describe(), "usage": llm.ledger.summary(),
        "llm_status": llm_status,
        "prompt_versions": _prompt_versions(), "git_commit": _git_commit(),
        "python": platform.python_version(), "dataset_sha256_16": ds.fingerprint(),
        "cutoffs": {r["case_id"]: r["as_of"] for r in reqs},
        "config": {"workers": args.workers, "provider": llm.provider.name, "allow_api": args.allow_api,
                   "max_calls": args.max_calls, "llm_scope": args.llm_scope, "cache_dir": os.path.relpath(args.cache_dir, ROOT)},
    }
    trace_dir.mkdir(parents=True, exist_ok=True)
    (trace_dir / "run_manifest.json").write_text(redact(json.dumps(manifest, indent=2)), encoding="utf-8")
    llm.ledger.dump(trace_dir / "llm_calls.jsonl")
    from collections import Counter
    print(f"wrote {len(rows)}/{len(reqs)} rows to {args.out}; errors={len(errors)}; traces in {trace_dir}")
    print(f"llm provider={llm.provider.name} status counts: {dict(Counter(llm_status.values()))}"
          + (f"; circuit breaker: {llm.breaker}" if llm.breaker else ""))
    for c, e in list(errors.items())[:10]:
        print("  ERROR", c, e)
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
