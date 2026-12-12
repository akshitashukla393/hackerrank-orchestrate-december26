"""Per-case agent traces (JSON Lines): every tool call, decision step and model call."""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from .llm.control import redact


def _safe(o: Any) -> Any:
    if isinstance(o, (set, frozenset)):
        return sorted(o)
    if isinstance(o, tuple):
        return list(o)
    if hasattr(o, "as_dict"):
        return o.as_dict()
    return str(o)


class Tracer:
    def __init__(self, case_id: str, run_id: str):
        self.case_id, self.run_id = case_id, run_id
        self.events: list[dict] = []
        self.t0 = time.time()

    def log(self, kind: str, name: str, **data: Any) -> None:
        self.events.append({"seq": len(self.events) + 1, "t": round(time.time() - self.t0, 4),
                            "kind": kind, "name": name, **data})

    def tool(self, name: str, args: dict, result_ids: list[str] | None = None, summary: Any = None) -> None:
        self.log("tool_call", name, args=args, result_ids=result_ids or [], summary=summary)

    def write(self, directory: Path) -> Path:
        directory.mkdir(parents=True, exist_ok=True)
        p = directory / f"{self.case_id}.jsonl"
        with p.open("w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps({"kind": "header", "case_id": self.case_id, "run_id": self.run_id},
                               ensure_ascii=False) + "\n")
            for e in self.events:  # API keys are scrubbed from every line before it is written
                f.write(redact(json.dumps(e, ensure_ascii=False, default=_safe)) + "\n")
        return p


def read_trace(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]
