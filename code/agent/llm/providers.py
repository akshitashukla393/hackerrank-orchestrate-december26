"""Offline providers: ``none`` (disabled) and ``fake`` (scripted, for tests and dry runs)."""
from __future__ import annotations

import json
import threading
from typing import Callable

from .base import LLMResult, Part, ProviderError


class NoneProvider:
    """LLM disabled: every call fails with ``disabled`` and the pipeline uses its deterministic output."""
    name, model = "none", "none"

    def generate_json(self, system, parts, schema, *, case_id, purpose):  # noqa: ARG002
        raise ProviderError("disabled", "LLM provider is 'none'")


class FakeProvider:
    """Deterministic provider. ``responder(system, parts, case_id) -> dict | str`` builds each answer;
    ``script`` is a list consumed in order whose items are dicts/strings (answers) or ProviderError
    instances (raised). Token counts are a chars/4 estimate so ledgers and reports can be exercised."""
    name = "fake"

    def __init__(self, responder: Callable | None = None, script: list | None = None, model: str = "fake-model"):
        self.model = model
        self.responder = responder or default_fake_answer
        self.script = list(script or [])
        self.calls: list[dict] = []
        self._lock = threading.Lock()

    def generate_json(self, system, parts: list[Part], schema, *, case_id, purpose):  # noqa: ARG002
        with self._lock:
            self.calls.append({"case_id": case_id, "purpose": purpose, "n_parts": len(parts)})
            item = self.script.pop(0) if self.script else None
        if isinstance(item, ProviderError):
            raise item
        out = item if item is not None else self.responder(system, parts, case_id)
        raw = out if isinstance(out, str) else json.dumps(out)
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as e:
            raise ProviderError("invalid_response", f"not JSON: {e}") from e
        if not isinstance(data, dict):
            raise ProviderError("invalid_response", "top-level JSON is not an object")
        n_in = sum(len(p.text) for p in parts if p.kind == "text") // 4 + len(system) // 4 + \
            258 * sum(1 for p in parts if p.kind == "image")
        return LLMResult(data=data, raw_text=raw, model_id=self.model, input_tokens=n_in,
                         output_tokens=len(raw) // 4)


def default_fake_answer(system: str, parts: list[Part], case_id: str) -> dict:  # noqa: ARG001
    """A plausible, schema-valid answer derived only from the evidence pack in the prompt."""
    pack = {}
    for p in parts:
        i = p.text.find("\n{") + 1 if p.kind == "text" else 0
        if p.kind == "text" and (p.text.startswith("{") or i > 0):
            try:
                pack = json.loads(p.text[i:])
                break
            except json.JSONDecodeError:
                continue
    plan = pack.get("deterministic_plan", {}).get("allocations", [])
    ads = pack.get("ads", [])
    target = plan[0]["ad_id"] if plan else (ads[0]["ad_id"] if ads else None)
    creative, tests = [], []
    if target and pack.get("asks", {}).get("creative_or_test"):
        creative.append({"ad_variant_id": target, "element": "primary copy",
                         "proposed_change": "State the qualifying action in the first line.",
                         "reference": None, "reason": "Make the next step explicit.", "source_id": None})
        tests.append({"arms": [f"current {target}", f"{target} with the action stated first"],
                      "varied": ["first line of copy"], "held_fixed": ["audience", "placement", "budget"],
                      "decision_rule": "Switch if cost per qualifying outcome falls and the secondary limit still holds.",
                      "ad_variant_id": target})
    return {"constraints": [], "creative_recommendations": creative, "proposed_tests": tests,
            "rationale": "Fund the placements in the deterministic plan; they are the qualifying options at the cutoff."}
