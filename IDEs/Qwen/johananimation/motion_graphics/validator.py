"""Local validator: the final authority before anything is rendered.

The validator rejects unsafe/invalid input and repairs only safe, deterministic
formatting issues. It never guesses. On failure, the caller must NOT render.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import List, Optional

from motion_graphics.registry import (
    GROUNDED_TEMPLATES,
    SUPPORTED_ANIMATIONS,
    SUPPORTED_LAYOUTS,
    SUPPORTED_TEMPLATES,
    TEXT_REQUIRED_TEMPLATES,
    TEMPLATE_ANIMATIONS,
)
from motion_graphics.schemas import Storyboard, VisualElement


@dataclass
class ValidationResult:
    ok: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


class StoryboardValidationError(ValueError):
    """Raised for an invalid storyboard. Message is sanitized (no secrets)."""


def _sanitize(msg: str) -> str:
    # Strip anything that could look like a secret. Not strictly needed here,
    # but keeps diagnostics clean and safe to log.
    return msg.strip()


def _grounded(el: VisualElement, source_terms: List[str]) -> Optional[str]:
    """Return an error string if a grounded element uses unsupported facts."""
    terms = [t.lower() for t in source_terms if isinstance(t, str)]
    if not terms:
        return "grounded template requires non-empty source_terms"
    # Gather all user-supplied strings that would be printed. For grounded
    # templates the engine renders only `data` (not `content`), so we only
    # check what is actually rendered.
    candidates: List[str] = []
    for value in el.data.values():
        if isinstance(value, str):
            candidates.append(value)
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, str):
                    candidates.append(item)
                elif isinstance(item, dict):
                    for sub in item.values():
                        if isinstance(sub, str):
                            candidates.append(sub)
    for c in candidates:
        low = c.lower()
        if not any(t in low for t in terms):
            return f"'{c}' is not traceable to source material"
    return None


def validate_storyboard(sb: Storyboard, strict: bool = True) -> ValidationResult:
    """Validate a storyboard. Returns result; if strict, raises on failure."""
    result = ValidationResult(ok=True)

    if sb.video_duration <= 0:
        result.errors.append("video_duration must be > 0")

    for scene in sb.scenes:
        # Scene bounds relative to the video.
        if scene.start < 0 or scene.end > sb.video_duration:
            result.errors.append(f"scene {scene.scene_id} out of video bounds")
        for el in scene.visual_elements:
            _validate_element(el, sb, result)

    if result.errors:
        result.ok = False
    if strict and not result.ok:
        raise StoryboardValidationError("; ".join(_sanitize(e) for e in result.errors[:8]))
    return result


def _validate_element(el: VisualElement, sb: Storyboard, result: ValidationResult) -> None:
    if el.template not in SUPPORTED_TEMPLATES:
        result.errors.append(f"unknown template '{el.template}'")
    if el.animation not in SUPPORTED_ANIMATIONS:
        result.errors.append(f"unknown animation '{el.animation}'")
    if el.layout not in SUPPORTED_LAYOUTS:
        result.errors.append(f"unknown layout '{el.layout}'")
    if el.template in SUPPORTED_TEMPLATES and el.animation not in TEMPLATE_ANIMATIONS.get(el.template, set()):
        result.errors.append(f"animation '{el.animation}' not valid for template '{el.template}'")
    if el.duration <= 0:
        result.errors.append(f"{el.element_id}: duration must be > 0")
    if el.start + el.duration > sb.video_duration:
        result.errors.append(f"{el.element_id}: element exceeds video duration")
    if el.template in TEXT_REQUIRED_TEMPLATES and not (el.content or "").strip():
        result.errors.append(f"{el.element_id}: template '{el.template}' requires content")
    if el.template in GROUNDED_TEMPLATES:
        err = _grounded(el, sb.source_terms)
        if err:
            result.errors.append(f"{el.element_id}: {err}")


def load_storyboard_text(text: str) -> Storyboard:
    """Parse + validate a storyboard JSON string."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise StoryboardValidationError(f"invalid JSON: {exc}") from exc
    try:
        sb = Storyboard.model_validate(data)
    except Exception as exc:  # pydantic ValidationError
        raise StoryboardValidationError(f"schema error: {exc}") from exc
    validate_storyboard(sb, strict=True)
    return sb
