"""Gemini adapter (google-genai) — Storytelling Director provider.

The SDK is imported lazily so that importing the subsystem never requires it.
"""
from __future__ import annotations

from motion_graphics.adapters.base import (
    ProviderAdapter,
    ProviderDependencyMissing,
    ProviderUnavailable,
)


class GeminiAdapter(ProviderAdapter):
    name = "gemini"

    def _make_client(self):
        try:
            from google import genai
        except ImportError as exc:
            raise ProviderDependencyMissing(
                "google-genai is not installed. See motion_graphics/requirements-motion.txt."
            ) from exc
        if not self.config.gemini_api_key:
            raise ProviderUnavailable("MOTION_GEMINI_API_KEY is not configured.")
        return genai.Client(api_key=self.config.gemini_api_key)

    def complete_json(self, system_prompt: str, user_prompt: str) -> str:
        model = self.config.gemini_model
        if not model:
            raise ProviderUnavailable("MOTION_GEMINI_MODEL is not configured; no model guessed.")
        client = self._make_client()
        resp = client.models.generate_content(
            model=model,
            contents=user_prompt,
            config={"system_instruction": system_prompt},
        )
        text = getattr(resp, "text", "")
        if not text:
            raise ProviderUnavailable("Gemini returned empty content.")
        return text
