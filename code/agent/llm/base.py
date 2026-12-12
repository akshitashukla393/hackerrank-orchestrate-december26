"""Provider-neutral LLM types: request parts, results, errors and the usage ledger.

Every provider (gemini, fake, none) implements ``generate_json``. Nothing here touches the network.
"""
from __future__ import annotations

import json
import threading
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Protocol

CONFIG_DIR = Path(__file__).resolve().parents[2] / "config"


@dataclass
class Part:
    """One piece of model input: text, or an image (bytes + mime) with the reason it was included."""
    kind: str                      # "text" | "image"
    text: str = ""
    data: bytes = b""
    mime: str = ""
    label: str = ""                # e.g. "ad_13 frame @3.0s"
    reason: str = ""               # why this asset is needed (recorded in the trace)

    @staticmethod
    def t(text: str) -> "Part":
        return Part("text", text=text)

    def digest_view(self) -> dict:
        """Hashable description (no raw bytes) used for cache keys and traces."""
        import hashlib
        if self.kind == "text":
            return {"kind": "text", "sha": hashlib.sha256(self.text.encode()).hexdigest()}
        return {"kind": "image", "mime": self.mime, "label": self.label,
                "sha": hashlib.sha256(self.data).hexdigest()}


@dataclass
class LLMResult:
    data: dict
    raw_text: str
    model_id: str
    input_tokens: int = 0
    output_tokens: int = 0
    thinking_tokens: int = 0
    cached: bool = False
    latency_s: float = 0.0
    attempts: int = 1


ERROR_KINDS = ("rate_limited", "quota_exhausted", "timeout", "server", "invalid_response", "auth",
               "unavailable", "disabled", "budget_exhausted", "bad_request")


class ProviderError(Exception):
    """A classified provider failure. ``retry_after`` is a server-suggested wait in seconds."""

    def __init__(self, kind: str, message: str = "", retry_after: float | None = None):
        assert kind in ERROR_KINDS, kind
        super().__init__(f"{kind}: {message}"[:500])
        self.kind, self.message, self.retry_after = kind, message[:500], retry_after


class LLMProvider(Protocol):
    name: str
    model: str

    def generate_json(self, system: str, parts: list[Part], schema: dict, *,
                      case_id: str, purpose: str) -> LLMResult: ...


def load_pricing() -> dict:
    p = CONFIG_DIR / "pricing.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"models": {}}


def price_of(model: str, input_tokens: int, output_tokens: int, pricing: dict | None = None) -> float | None:
    """Paid-tier USD for the given tokens (thinking tokens are billed as output). None if unknown."""
    pricing = pricing or load_pricing()
    m = pricing.get("models", {}).get(model)
    if not m:
        return None
    return input_tokens / 1e6 * m["input_per_mtok"] + output_tokens / 1e6 * m["output_per_mtok"]


@dataclass
class CallRecord:
    ts: float
    case_id: str
    purpose: str
    provider: str
    model: str
    status: str                    # ok | cached | error:<kind>
    input_tokens: int = 0
    output_tokens: int = 0
    thinking_tokens: int = 0
    latency_s: float = 0.0
    attempts: int = 0
    images: int = 0
    served_model: str = ""        # model version the API reports (may carry a suffix)


class UsageLedger:
    """Thread-safe record of every model call (fresh, cached or failed)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.calls: list[CallRecord] = []
        self.events: list[dict] = []          # quota / breaker events

    def record(self, rec: CallRecord) -> None:
        with self._lock:
            self.calls.append(rec)

    def event(self, kind: str, **data: Any) -> None:
        with self._lock:
            self.events.append({"ts": time.time(), "kind": kind, **data})

    def summary(self) -> dict:
        pricing = load_pricing()
        with self._lock:
            calls = list(self.calls)
        per: dict[str, dict] = {}
        for c in calls:
            m = per.setdefault(c.model, {"fresh_calls": 0, "cached_calls": 0, "failed_calls": 0, "attempts": 0,
                                         "input_tokens": 0, "output_tokens": 0, "thinking_tokens": 0,
                                         "cached_input_tokens": 0, "cached_output_tokens": 0, "images": 0,
                                         "served_models": []})
            if c.served_model and c.served_model not in m["served_models"]:
                m["served_models"].append(c.served_model)
            m["attempts"] += c.attempts
            m["images"] += c.images
            if c.status == "ok":
                m["fresh_calls"] += 1
                m["input_tokens"] += c.input_tokens
                m["output_tokens"] += c.output_tokens
                m["thinking_tokens"] += c.thinking_tokens
            elif c.status == "cached":
                m["cached_calls"] += 1
                m["cached_input_tokens"] += c.input_tokens
                m["cached_output_tokens"] += c.output_tokens + c.thinking_tokens
            else:
                m["failed_calls"] += 1
        for model, m in per.items():
            cost = price_of(model, m["input_tokens"], m["output_tokens"] + m["thinking_tokens"], pricing)
            m["paid_equivalent_usd"] = round(cost, 6) if cost is not None else None
        return {"per_model": per, "events": list(self.events), "n_records": len(calls)}

    def dump(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            lines = [json.dumps(asdict(c)) for c in self.calls]
        path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
