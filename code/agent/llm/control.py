"""Call controls shared by all providers: response cache, rate limiter, daily quota counter, secrets redaction."""
from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Callable

try:
    from zoneinfo import ZoneInfo
    _PT = ZoneInfo("America/Los_Angeles")
except Exception:  # noqa: BLE001 - tz database missing: fall back to UTC days
    _PT = None

SECRET_ENV = ("GEMINI_API_KEY", "GOOGLE_API_KEY")
_KEY_PATTERN = re.compile(r"AIza[0-9A-Za-z_\-]{20,}")


def redact(text: str) -> str:
    """Remove any configured API key (and anything shaped like a Google API key) from text."""
    for name in SECRET_ENV:
        v = os.environ.get(name)
        if v and len(v) >= 8:
            text = text.replace(v, "[REDACTED]")
    return _KEY_PATTERN.sub("[REDACTED]", text)


def quota_day(now: float | None = None) -> str:
    """Gemini daily quotas reset at midnight Pacific time."""
    dt = datetime.fromtimestamp(now if now is not None else time.time(), tz=_PT) if _PT else \
        datetime.utcfromtimestamp(now if now is not None else time.time())
    return dt.strftime("%Y-%m-%d")


def cache_key(model: str, prompt_version: str, system: str, parts_view: list[dict], schema: dict) -> str:
    blob = json.dumps({"m": model, "pv": prompt_version, "s": system, "p": parts_view, "sc": schema},
                      sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


class ResponseCache:
    """Disk cache of validated-JSON responses + their original token usage. Reruns make no new calls."""

    def __init__(self, directory: Path | None):
        self.dir = directory
        if directory:
            directory.mkdir(parents=True, exist_ok=True)

    def get(self, key: str) -> dict | None:
        if not self.dir:
            return None
        p = self.dir / f"{key}.json"
        if not p.exists():
            return None
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None                      # a corrupt entry is treated as a miss

    def put(self, key: str, entry: dict) -> None:
        if not self.dir:
            return
        tmp = self.dir / f".{key}.{threading.get_ident()}.tmp"
        tmp.write_text(json.dumps(entry, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.dir / f"{key}.json")


class RateLimiter:
    """Spaces requests to at most ``rpm`` per minute across threads."""

    def __init__(self, rpm: float, clock: Callable[[], float] = time.monotonic,
                 sleep: Callable[[float], None] = time.sleep):
        self.interval = 60.0 / rpm if rpm and rpm > 0 else 0.0
        self.clock, self.sleep = clock, sleep
        self._lock = threading.Lock()
        self._next = 0.0

    def wait(self) -> None:
        if not self.interval:
            return
        with self._lock:
            now = self.clock()
            start = max(now, self._next)
            self._next = start + self.interval
        if start > now:
            self.sleep(start - now)


class DailyQuota:
    """Persistent count of fresh calls per model per Pacific day, so a run never exceeds the
    configured daily limit even across several invocations, and resumes the next day."""

    def __init__(self, directory: Path | None, model: str, limit: int | None,
                 clock: Callable[[], float] = time.time):
        self.dir, self.model, self.limit, self.clock = directory, model, limit, clock
        self._lock = threading.Lock()

    def _path(self) -> Path | None:
        return self.dir / f"quota_{quota_day(self.clock())}_{self.model}.json" if self.dir else None

    def used(self) -> int:
        p = self._path()
        if not p or not p.exists():
            return 0
        try:
            return int(json.loads(p.read_text())["calls"])
        except (OSError, ValueError, KeyError):
            return 0

    def try_acquire(self) -> bool:
        """Reserve one call for today; False when the daily limit is reached."""
        with self._lock:
            n = self.used()
            if self.limit is not None and n >= self.limit:
                return False
            p = self._path()
            if p:
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(json.dumps({"day_pacific": quota_day(self.clock()), "model": self.model,
                                         "calls": n + 1}), encoding="utf-8")
            return True
