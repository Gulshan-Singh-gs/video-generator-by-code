"""Subsystem-specific configuration. Reads ONLY MOTION_* environment variables.

Deliberately does not touch any existing configuration, environment variable,
or .env file. Keeps the feature disabled by default.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

_ENABLED = "MOTION_GRAPHICS_ENABLED"
_GEMINI_KEY = "MOTION_GEMINI_API_KEY"
_GEMINI_MODEL = "MOTION_GEMINI_MODEL"
_NVIDIA_KEY = "MOTION_NVIDIA_API_KEY"
_NVIDIA_MODEL = "MOTION_NVIDIA_MODEL"
_CACHE = "MOTION_CACHE_ENABLED"
_OUTPUT_DIR = "MOTION_OUTPUT_DIR"
_LOG_LEVEL = "MOTION_LOG_LEVEL"

_PREFIX = "MOTION_"


@dataclass
class MotionConfig:
    """Parsed configuration for the motion-graphics subsystem."""

    enabled: bool = False
    gemini_api_key: str = ""
    gemini_model: str = ""
    nvidia_api_key: str = ""
    nvidia_model: str = ""
    cache_enabled: bool = True
    output_dir: Optional[Path] = None
    log_level: str = "INFO"

    @classmethod
    def from_env(cls, env: Optional[dict] = None) -> "MotionConfig":
        env = env if env is not None else os.environ
        bools = {"true": True, "1": True, "yes": True, "false": False, "0": False, "no": False}
        def _bool(v: Optional[str], default: bool) -> bool:
            if not v:
                return default
            return bools.get(str(v).strip().lower(), default)

        out_dir_s = env.get(_OUTPUT_DIR, "").strip()
        output_dir = Path(out_dir_s) if out_dir_s else None
        return cls(
            enabled=_bool(env.get(_ENABLED), False),
            gemini_api_key=env.get(_GEMINI_KEY, "") or "",
            gemini_model=env.get(_GEMINI_MODEL, "") or "",
            nvidia_api_key=env.get(_NVIDIA_KEY, "") or "",
            nvidia_model=env.get(_NVIDIA_MODEL, "") or "",
            cache_enabled=_bool(env.get(_CACHE), True),
            output_dir=output_dir,
            log_level=(env.get(_LOG_LEVEL, "INFO") or "INFO").upper(),
        )

    @property
    def has_gemini(self) -> bool:
        return bool(self.gemini_api_key and self.gemini_model)

    @property
    def has_nvidia(self) -> bool:
        return bool(self.nvidia_api_key and self.nvidia_model)

    def effective_output_dir(self, project_root: Path) -> Path:
        if self.output_dir is not None:
            return self.output_dir.resolve()
        return (project_root / "motion_graphics" / "output").resolve()
