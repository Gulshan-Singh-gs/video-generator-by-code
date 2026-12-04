"""Provider adapter protocol. Imports of optional SDKs happen lazily, only when
a provider is actually invoked (never at import time).
"""
from __future__ import annotations

from abc import ABC, abstractmethod


class ProviderError(Exception):
    """Base class for provider failures."""


class ProviderUnavailable(ProviderError):
    """Provider not configured / not reachable."""


class ProviderDependencyMissing(ProviderError):
    """Optional SDK package is not installed."""


class ProviderAdapter(ABC):
    name: str = "base"

    def __init__(self, config) -> None:
        self.config = config

    @abstractmethod
    def complete_json(self, system_prompt: str, user_prompt: str) -> str:
        """Return raw provider text (expected to contain a JSON object)."""
        raise NotImplementedError
