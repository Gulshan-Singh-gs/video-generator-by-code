"""Registries for supported templates, animations, and layout presets.

The renderer rejects any name not present here. Adding a new animation template
only after its implementation and tests exist.
"""
from __future__ import annotations

from typing import Dict, Set

from motion_graphics.schemas import LayoutPreset

SUPPORTED_TEMPLATES: Set[str] = {
    "dramatic_reveal",
    "keyword_emphasis",
    "historical_date",
    "lower_third",
    "image_parallax",
    "timeline",
    "infographic",
    "diagram",
    "section_title",
    "minimal",
}

SUPPORTED_ANIMATIONS: Set[str] = {
    "fade_in",
    "fade_out",
    "slide_up",
    "slide_down",
    "slide_left",
    "slide_right",
    "scale_in",
    "line_draw",
    "counter_reveal",
    "dramatic_reveal",
    "image_parallax",
    "none",
}

SUPPORTED_LAYOUTS: Set[str] = {preset.value for preset in LayoutPreset}

# Templates that assert facts and therefore require grounding.
GROUNDED_TEMPLATES: Set[str] = {"historical_date", "timeline", "infographic", "diagram"}

# Templates that require textual content.
TEXT_REQUIRED_TEMPLATES: Set[str] = {
    "dramatic_reveal",
    "keyword_emphasis",
    "section_title",
}

# Which animations each template may use.
TEMPLATE_ANIMATIONS: Dict[str, Set[str]] = {
    "dramatic_reveal": {"dramatic_reveal", "scale_in", "fade_in", "none"},
    "keyword_emphasis": {"scale_in", "fade_in", "slide_up", "none"},
    "historical_date": {"fade_in", "slide_up", "none", "counter_reveal"},
    "lower_third": {"slide_up", "fade_in", "none"},
    "image_parallax": {"image_parallax"},
    "timeline": {"line_draw", "fade_in", "none"},
    "infographic": {"counter_reveal", "fade_in", "none"},
    "diagram": {"line_draw", "fade_in", "none"},
    "section_title": {"fade_in", "scale_in", "none"},
    "minimal": {"none"},
}

# Safe margins as a fraction of width/height (the underlying ChannelProfile
# safe zone is also honored by the renderer).
SAFE_MARGIN_FRACTION: float = 0.06
