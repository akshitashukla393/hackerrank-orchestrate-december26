"""Google Gemini provider (official ``google-genai`` SDK).

Only constructed when the run explicitly enables it (``--llm gemini --allow-api``). The API key is read
from ``GEMINI_API_KEY`` and is never logged. All SDK failures are mapped to ``ProviderError`` kinds:

    429 per-minute limit   -> wait (server RetryInfo delay, else backoff) and retry
    429 per-day quota      -> quota_exhausted (caller opens a circuit breaker; no more calls this run)
    5xx / timeout / network-> exponential backoff with jitter, up to ``max_attempts``
    400                    -> bad_request (no retry)   401/403 -> auth   404 -> unavailable (model id)
    non-JSON / empty text  -> invalid_response (caller does one repair attempt, then falls back)
"""
from __future__ import annotations

import json
import os
import random
import re
import time
from typing import Any, Callable

from .base import LLMResult, Part, ProviderError
from .control import redact


def _details(err: Any) -> dict:
    d = getattr(err, "details", None)
    if isinstance(d, list) and d:
        d = d[0]
    if isinstance(d, dict) and "error" in d and isinstance(d["error"], dict):
        d = d["error"]
    return d if isinstance(d, dict) else {}


def _retry_delay(details: dict) -> float | None:
    for item in details.get("details", []) or []:
        if isinstance(item, dict) and "RetryInfo" in str(item.get("@type", "")):
            m = re.match(r"([\d.]+)s", str(item.get("retryDelay", "")))
            if m:
                return float(m.group(1))
    return None


def _is_daily(details: dict) -> bool:
    text = json.dumps(details).lower()
    return "perday" in text or "per_day" in text or "requests per day" in text or "daily" in text


def classify(err: BaseException) -> ProviderError:
    """Map an SDK / transport exception to a ProviderError (never includes the API key)."""
    if isinstance(err, ProviderError):
        return err
    code = getattr(err, "code", None)
    details = _details(err)
    msg = redact(str(getattr(err, "message", None) or err))
    if code == 429:
        if _is_daily(details):
            return ProviderError("quota_exhausted", msg, _retry_delay(details))
        return ProviderError("rate_limited", msg, _retry_delay(details))
    if code in (401, 403):
        return ProviderError("auth", msg)
    if code == 404:
        return ProviderError("unavailable", msg)
    if code == 400:
        return ProviderError("bad_request", msg)
    if isinstance(code, int) and code >= 500:
        return ProviderError("server", msg, _retry_delay(details))
    name = type(err).__name__.lower()
    if "timeout" in name or isinstance(err, TimeoutError):
        return ProviderError("timeout", msg)
    if "connect" in name or "network" in name or "remoteprotocol" in name:
        return ProviderError("server", msg)
    return ProviderError("server", f"{type(err).__name__}: {msg}")


RETRYABLE = ("rate_limited", "server", "timeout")


class GeminiProvider:
    name = "gemini"

    def __init__(self, model: str, *, api_key: str | None = None, timeout_s: float = 90.0,
                 thinking_level: str | None = "low", media_resolution: str | None = "low",
                 max_output_tokens: int = 4096, max_attempts: int = 4, max_wait_s: float = 120.0,
                 client: Any = None, sleep: Callable[[float], None] = time.sleep, rng: random.Random | None = None):
        self.model = model
        self.timeout_s, self.thinking_level, self.media_resolution = timeout_s, thinking_level, media_resolution
        self.max_output_tokens, self.max_attempts, self.max_wait_s = max_output_tokens, max_attempts, max_wait_s
        self._client = client
        self._api_key = api_key           # held only in memory; never serialized
        self.sleep, self.rng = sleep, rng or random.Random(0)

    # -- client (lazy; creating it makes no request) --------------------------------------------
    def _get_client(self):
        if self._client is None:
            from google import genai
            from google.genai import types
            key = self._api_key or os.environ.get("GEMINI_API_KEY")
            if not key:
                raise ProviderError("auth", "GEMINI_API_KEY is not set")
            self._client = genai.Client(api_key=key, http_options=types.HttpOptions(
                timeout=int(self.timeout_s * 1000), retry_options=types.HttpRetryOptions(attempts=1)))
        return self._client

    def _config(self, system: str, schema: dict):
        from google.genai import types
        kw: dict[str, Any] = dict(system_instruction=system, temperature=0.0, seed=7,
                                  response_mime_type="application/json", response_json_schema=schema,
                                  max_output_tokens=self.max_output_tokens)
        if self.thinking_level:
            kw["thinking_config"] = types.ThinkingConfig(thinking_level=self.thinking_level.upper())
        if self.media_resolution:
            kw["media_resolution"] = f"MEDIA_RESOLUTION_{self.media_resolution.upper()}"
        return types.GenerateContentConfig(**kw)

    @staticmethod
    def _contents(parts: list[Part]):
        from google.genai import types
        out = []
        for p in parts:
            if p.kind == "text":
                out.append(types.Part.from_text(text=p.text))
            else:
                out.append(types.Part.from_bytes(data=p.data, mime_type=p.mime))
        return out

    def _backoff(self, attempt: int, err: ProviderError) -> float:
        if err.retry_after:
            return min(self.max_wait_s, err.retry_after + self.rng.uniform(0, 1))
        base = 2.0 if err.kind != "rate_limited" else 10.0
        return min(self.max_wait_s, base * (2 ** (attempt - 1)) + self.rng.uniform(0, 1))

    # -- model availability (metadata request; not a generation call) ------------------------------
    def check_model(self) -> dict:
        """One ``models.get`` request. Returns the model's published metadata or raises ProviderError."""
        try:
            m = self._get_client().models.get(model=self.model)
        except ProviderError:
            raise
        except Exception as e:  # noqa: BLE001
            raise classify(e) from None
        return {k: getattr(m, k, None) for k in ("name", "display_name", "version", "input_token_limit",
                                                 "output_token_limit", "supported_actions", "thinking",
                                                 "temperature", "max_temperature")}

    # -- call -------------------------------------------------------------------------------------
    def generate_json(self, system: str, parts: list[Part], schema: dict, *, case_id: str, purpose: str) -> LLMResult:  # noqa: ARG002
        client = self._get_client()
        config, contents = self._config(system, schema), self._contents(parts)
        t0 = time.time()
        last: ProviderError | None = None
        for attempt in range(1, self.max_attempts + 1):
            try:
                resp = client.models.generate_content(model=self.model, contents=contents, config=config)
            except Exception as e:  # noqa: BLE001 - every failure is classified
                last = classify(e)
                if last.kind in RETRYABLE and attempt < self.max_attempts:
                    self.sleep(self._backoff(attempt, last))
                    continue
                raise last from None
            um = getattr(resp, "usage_metadata", None)
            n_in = int(getattr(um, "prompt_token_count", 0) or 0)
            n_out = int(getattr(um, "candidates_token_count", 0) or 0)
            n_th = int(getattr(um, "thoughts_token_count", 0) or 0)
            text = getattr(resp, "text", None)
            model_id = getattr(resp, "model_version", None) or self.model
            if not text:
                err = ProviderError("invalid_response", "empty response (blocked or truncated)")
                err.usage = (n_in, n_out, n_th)  # type: ignore[attr-defined]
                raise err
            try:
                data = json.loads(text)
            except json.JSONDecodeError as e:
                err = ProviderError("invalid_response", f"not JSON: {e}")
                err.usage = (n_in, n_out, n_th)  # type: ignore[attr-defined]
                raise err from None
            if not isinstance(data, dict):
                raise ProviderError("invalid_response", "top-level JSON is not an object")
            return LLMResult(data=data, raw_text=text, model_id=model_id, input_tokens=n_in, output_tokens=n_out,
                             thinking_tokens=n_th, latency_s=round(time.time() - t0, 3), attempts=attempt)
        raise last or ProviderError("server", "no attempt made")
