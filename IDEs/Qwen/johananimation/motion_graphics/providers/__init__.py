"""Provider factory + prompt-hash response cache.

Clients are constructed lazily. Nothing here runs at import time.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Optional

from motion_graphics.adapters.base import ProviderAdapter
from motion_graphics.adapters.gemini_adapter import GeminiAdapter
from motion_graphics.adapters.nvidia_adapter import NvidiaAdapter

_CACHE_DIR = Path(__file__).resolve().parent.parent / "cache"


def make_adapter(kind: str, config) -> ProviderAdapter:
    if kind == "gemini":
        return GeminiAdapter(config)
    if kind == "nvidia":
        return NvidiaAdapter(config)
    raise ValueError(f"unknown provider kind: {kind}")


class ResponseCache:
    """Simple deterministic prompt-hash cache (JSON)."""

    def __init__(self, root: Path = _CACHE_DIR, enabled: bool = True) -> None:
        self.root = root
        self.enabled = enabled

    def _key_path(self, key: str) -> Path:
        return self.root / f"{key}.json"

    @staticmethod
    def hash_key(system: str, user: str, model: str, schema_version: str) -> str:
        payload = f"{system}|{user}|{model}|{schema_version}"
        return hashlib.md5(payload.encode("utf-8")).hexdigest()

    def get(self, key: str) -> Optional[str]:
        if not self.enabled:
            return None
        path = self._key_path(key)
        if not path.exists():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8")).get("text")
        except Exception:
            return None

    def put(self, key: str, text: str) -> None:
        if not self.enabled:
            return
        self.root.mkdir(parents=True, exist_ok=True)
        self._key_path(key).write_text(
            json.dumps({"text": text}), encoding="utf-8"
        )
