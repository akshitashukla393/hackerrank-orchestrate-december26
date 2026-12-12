"""Modular LLM layer. Providers: ``none`` (default, no calls), ``fake`` (offline), ``gemini`` (opt-in)."""
from .base import LLMResult, Part, ProviderError, UsageLedger  # noqa: F401
from .client import LLM  # noqa: F401
