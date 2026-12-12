"""The LLM facade the pipeline talks to: cache -> breaker -> quota/budget -> rate limit -> provider.

    llm = LLM.from_config(provider="none")                  # default: no calls at all
    llm = LLM.from_config(provider="fake")                  # offline, deterministic
    llm = LLM.from_config(provider="gemini", allow_api=True)  # live calls (explicit opt-in only)

A cached response is returned without any provider call, so an interrupted or quota-limited run can be
resumed later (even on another day) and only the cases that fell back are sent again.
"""
from __future__ import annotations

import os
import threading
import time
from pathlib import Path

from .base import CallRecord, LLMResult, Part, ProviderError, UsageLedger
from .control import DailyQuota, RateLimiter, ResponseCache, cache_key, redact
from .providers import FakeProvider, NoneProvider

CODE_DIR = Path(__file__).resolve().parents[2]
DEFAULT_CACHE = CODE_DIR / ".cache" / "llm"
DEFAULT_MODEL = "gemini-3.1-flash-lite"


def load_dotenv(paths: list[Path] | None = None) -> None:
    """Load KEY=VALUE lines from a git-excluded .env without printing anything; env vars win."""
    for p in paths or [CODE_DIR.parent / ".env", CODE_DIR / ".env"]:
        if not p.exists():
            continue
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            v = v.split(" #", 1)[0].strip().strip('"').strip("'")
            if v:                               # empty values leave defaults in place
                os.environ.setdefault(k.strip(), v)


class LLM:
    def __init__(self, provider, *, prompt_version: str = "", cache: ResponseCache | None = None,
                 limiter: RateLimiter | None = None, quota: DailyQuota | None = None,
                 max_calls: int | None = None, ledger: UsageLedger | None = None,
                 config: dict | None = None):
        self.provider = provider
        self.prompt_version = prompt_version
        self.cache = cache or ResponseCache(None)
        self.limiter = limiter or RateLimiter(0)
        self.quota = quota
        self.max_calls = max_calls
        self.ledger = ledger or UsageLedger()
        self.config = config or {}
        self._lock = threading.Lock()
        self._fresh = 0
        self.breaker: str | None = None       # set to the reason once calls must stop for this run

    @property
    def enabled(self) -> bool:
        return self.provider.name != "none"

    @classmethod
    def from_config(cls, provider: str | None = None, *, allow_api: bool = False, model: str | None = None,
                    max_calls: int | None = None, cache_dir: Path | None = DEFAULT_CACHE, prompt_version: str = "",
                    fake: FakeProvider | None = None, gemini_client=None) -> "LLM":
        load_dotenv()
        provider = (provider or os.environ.get("LLM_PROVIDER") or "none").lower()
        cfg = {"provider": provider, "allow_api": allow_api}
        if provider == "none":
            return cls(NoneProvider(), prompt_version=prompt_version, config=cfg)
        if provider == "fake":
            return cls(fake or FakeProvider(), prompt_version=prompt_version, max_calls=max_calls,
                       cache=ResponseCache(cache_dir / "fake" if cache_dir else None), config=cfg)
        if provider != "gemini":
            raise ValueError(f"unknown LLM provider {provider!r} (use none, fake or gemini)")
        if not allow_api and gemini_client is None:
            raise PermissionError("Gemini calls are disabled by default; pass --allow-api to enable them")
        from .gemini import GeminiProvider
        model = model or os.environ.get("GEMINI_MODEL") or DEFAULT_MODEL
        rpm = float(os.environ.get("GEMINI_RPM", "10"))
        daily = os.environ.get("GEMINI_DAILY_LIMIT", "450")
        max_calls = max_calls if max_calls is not None else (int(os.environ["GEMINI_MAX_CALLS"])
                                                             if os.environ.get("GEMINI_MAX_CALLS") else None)
        prov = GeminiProvider(model, client=gemini_client,
                              thinking_level=os.environ.get("GEMINI_THINKING_LEVEL", "low") or None,
                              media_resolution=os.environ.get("GEMINI_MEDIA_RESOLUTION", "low") or None,
                              timeout_s=float(os.environ.get("GEMINI_TIMEOUT_S", "90")),
                              max_attempts=max(1, int(os.environ.get("GEMINI_MAX_ATTEMPTS", "4"))))
        cfg.update({"model": model, "rpm": rpm, "daily_limit": int(daily) if daily else None, "max_calls": max_calls,
                    "thinking_level": prov.thinking_level, "media_resolution": prov.media_resolution,
                    "timeout_s": prov.timeout_s, "max_attempts": prov.max_attempts})
        return cls(prov, prompt_version=prompt_version, max_calls=max_calls, config=cfg,
                   cache=ResponseCache(cache_dir / model if cache_dir else None), limiter=RateLimiter(rpm),
                   quota=DailyQuota(cache_dir, model, int(daily) if daily else None) if cache_dir else None)

    def describe(self) -> dict:
        return {"provider": self.provider.name, "model": getattr(self.provider, "model", None),
                "prompt_version": self.prompt_version, "breaker": self.breaker, **self.config}

    # ------------------------------------------------------------------------------------------
    def _fail(self, case_id, purpose, kind, images, attempts=0) -> None:
        self.ledger.record(CallRecord(time.time(), case_id, purpose, self.provider.name,
                                      getattr(self.provider, "model", "?"), f"error:{kind}", attempts=attempts,
                                      images=images))

    def call(self, *, case_id: str, purpose: str, system: str, parts: list[Part], schema: dict,
             repair_hint: str | None = None) -> LLMResult:
        """Return a JSON object from the model or raise ProviderError. Never raises anything else."""
        model = getattr(self.provider, "model", "?")
        images = sum(1 for p in parts if p.kind == "image")
        key = cache_key(model, self.prompt_version, system, [p.digest_view() for p in parts], schema)
        hit = self.cache.get(key)
        if hit is not None:
            u = hit.get("usage", {})
            self.ledger.record(CallRecord(time.time(), case_id, purpose, self.provider.name, model,
                                          "cached", u.get("input", 0), u.get("output", 0), u.get("thinking", 0),
                                          0.0, 0, images, served_model=hit.get("model_id", "")))
            return LLMResult(data=hit["data"], raw_text=hit.get("raw_text", ""), model_id=hit.get("model_id", model),
                             input_tokens=u.get("input", 0), output_tokens=u.get("output", 0),
                             thinking_tokens=u.get("thinking", 0), cached=True)
        if self.breaker:
            self._fail(case_id, purpose, "quota_exhausted", images)
            raise ProviderError("quota_exhausted", f"circuit open: {self.breaker}")
        with self._lock:
            if self.max_calls is not None and self._fresh >= self.max_calls:
                kind = "budget_exhausted"
            elif self.quota is not None and not self.quota.try_acquire():
                kind = "quota_exhausted"
                self.breaker = "configured daily limit reached"
                self.ledger.event("daily_limit_reached", model=model, used=self.quota.used())
            else:
                kind = None
                self._fresh += 1
        if kind:
            self._fail(case_id, purpose, kind, images)
            raise ProviderError(kind, "call not made")
        self.limiter.wait()
        attempt_parts = parts
        for round_ in (1, 2):                 # second round = one repair attempt for malformed JSON
            try:
                res = self.provider.generate_json(system, attempt_parts, schema, case_id=case_id, purpose=purpose)
            except ProviderError as e:
                usage = getattr(e, "usage", (0, 0, 0))
                self.ledger.record(CallRecord(time.time(), case_id, purpose, self.provider.name, model,
                                              f"error:{e.kind}", usage[0], usage[1], usage[2], 0.0, 1, images))
                if e.kind == "quota_exhausted":
                    self.breaker = redact(e.message)[:200] or "provider reported daily quota exhausted"
                    self.ledger.event("quota_exhausted", model=model, case_id=case_id)
                if e.kind == "invalid_response" and round_ == 1:
                    attempt_parts = parts + [Part.t(repair_hint or "Your previous answer was not valid JSON for the "
                                                    "schema. Reply again with one JSON object only.")]
                    with self._lock:
                        if self.max_calls is not None and self._fresh >= self.max_calls:
                            raise
                        if self.quota is not None and not self.quota.try_acquire():
                            self.breaker = "configured daily limit reached"
                            raise
                        self._fresh += 1
                    self.limiter.wait()
                    continue
                raise
            except Exception as e:  # noqa: BLE001 - a provider bug must not crash the run
                self._fail(case_id, purpose, "server", images, 1)
                raise ProviderError("server", redact(repr(e))) from None
            self.ledger.record(CallRecord(time.time(), case_id, purpose, self.provider.name, model, "ok",
                                          res.input_tokens, res.output_tokens, res.thinking_tokens, res.latency_s,
                                          res.attempts, images, served_model=res.model_id))
            self.cache.put(key, {"data": res.data, "raw_text": res.raw_text, "model_id": res.model_id,
                                 "usage": {"input": res.input_tokens, "output": res.output_tokens,
                                           "thinking": res.thinking_tokens},
                                 "case_id": case_id, "purpose": purpose, "prompt_version": self.prompt_version})
            return res
        raise ProviderError("invalid_response", "repair attempt failed")  # pragma: no cover
