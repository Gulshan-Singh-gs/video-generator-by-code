"""Motion Design Planner (NVIDIA NIM) with deterministic local defaults.

Converts a validated storyboard into concrete RenderOverlay instructions.
Never changes scene boundaries, timing, or factual content. Unknown/invalid
provider output falls back to the local deterministic mapping.
"""
from __future__ import annotations

from typing import List, Optional

from motion_graphics.providers import ResponseCache, make_adapter
from motion_graphics.registry import SUPPORTED_ANIMATIONS, SUPPORTED_LAYOUTS, TEMPLATE_ANIMATIONS
from motion_graphics.schemas import RenderOverlay, Storyboard, VisualElement


def _default_animation(template: str) -> str:
    allowed = TEMPLATE_ANIMATIONS.get(template, {"none"})
    for name in ("fade_in", "scale_in", "slide_up", "none"):
        if name in allowed and name != "image_parallax":
            return name
    return "none"


def default_overlays(sb: Storyboard) -> List[RenderOverlay]:
    """Deterministic local mapping (authoritative fallback)."""
    overlays: List[RenderOverlay] = []
    for scene in sb.scenes:
        for el in scene.visual_elements:
            overlays.append(RenderOverlay(
                element=el,
                scene_id=scene.scene_id,
                canvas_width=sb.resolution.width,
                canvas_height=sb.resolution.height,
                fps=sb.fps,
                animation=el.animation if el.animation in SUPPORTED_ANIMATIONS else _default_animation(el.template),
                template=el.template,
            ))
    return overlays


def _apply_provider_mapping(sb: Storyboard, mapping: dict) -> List[RenderOverlay]:
    """Apply a provider mapping (id-> {animation, layout}) safely."""
    overlays = default_overlays(sb)
    by_id = {o.element.element_id: o for o in overlays}
    for key, val in (mapping or {}).items():
        ov = by_id.get(key)
        if ov is None:
            continue
        if isinstance(val, dict):
            anim = val.get("animation")
            layout = val.get("layout")
            if anim in SUPPORTED_ANIMATIONS and anim in TEMPLATE_ANIMATIONS.get(ov.template, set()):
                ov.animation = anim
            if layout in SUPPORTED_LAYOUTS:
                ov.layout = layout
    return overlays


def plan_overlays(sb: Storyboard, cfg=None) -> List[RenderOverlay]:
    """Produce overlays; use NIM if configured and valid, else local defaults."""
    if cfg is not None and cfg.has_nvidia:
        try:
            adapter = make_adapter("nvidia", cfg)
            cache = ResponseCache(enabled=cfg.cache_enabled)
            user = sb.model_dump_json(indent=2)
            system = (
                "You are a motion design planner. Map each visual element to "
                "canvas animation/layout instructions. Return ONLY JSON like "
                '{"<element_id>": {"animation": "...", "layout": "..."}}. '
                "Never change timing, scene boundaries, or content. Use only "
                "animations from the allowed registry."
            )
            key = ResponseCache.hash_key(system, user, cfg.nvidia_model, "1.0")
            text = cache.get(key)
            if text is None:
                text = adapter.complete_json(system, user)
                cache.put(key, text)
            import json
            mapping = json.loads(text)
            return _apply_provider_mapping(sb, mapping)
        except Exception:
            return default_overlays(sb)
    return default_overlays(sb)
