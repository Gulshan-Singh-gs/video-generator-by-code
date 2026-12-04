"""NVIDIA NIM adapter (OpenAI-compatible) — Motion Design Planner provider.

Also imported lazily. Uses the user-configured model id; never guessed.
"""
from __future__ import annotations

import time

from motion_graphics.adapters.base import (
    ProviderAdapter,
    ProviderDependencyMissing,
    ProviderUnavailable,
)

_NIM_BASE_URL = "https://integrate.api.nvidia.com/v1"
_MAX_RETRIES = 2
_RETRY_BACKOFF_S = 1.0


class NvidiaAdapter(ProviderAdapter):
    name = "nvidia"

    def complete_json(self, system_prompt: str, user_prompt: str) -> str:
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise ProviderDependencyMissing(
                "openai is not installed (used for NVIDIA NIM). See motion_graphics/requirements-motion.txt."
            ) from exc

        model = self.config.nvidia_model
        if not model:
            raise ProviderUnavailable("MOTION_NVIDIA_MODEL is not configured; no model guessed.")
        if not self.config.nvidia_api_key:
            raise ProviderUnavailable("MOTION_NVIDIA_API_KEY is not configured.")

        client = OpenAI(base_url=_NIM_BASE_URL, api_key=self.config.nvidia_api_key, timeout=30.0)
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        last_err: Exception | None = None
        for attempt in range(_MAX_RETRIES + 1):
            try:
                resp = client.chat.completions.create(
                    model=model, messages=messages, temperature=0.2
                )
                content = resp.choices[0].message.content
                if not content:
                    raise ProviderUnavailable("NIM returned empty content.")
                return content
            except ProviderUnavailable:
                raise
            except Exception as exc:  # transient network/API
                last_err = exc
                if attempt < _MAX_RETRIES:
                    time.sleep(_RETRY_BACKOFF_S * (attempt + 1))
        raise ProviderUnavailable(f"NIM transient failure: {last_err}")
