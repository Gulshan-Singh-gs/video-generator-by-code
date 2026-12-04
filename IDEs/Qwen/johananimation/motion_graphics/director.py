"""Storytelling Director (Gemini) with a deterministic, provider-offline path.

Gemini proposes narrative beats -> visuals. The offline path yields a valid,
minimal storyboard so the subsystem is fully usable with zero provider config.

Factual grounding: the offline director never invents content; it only mirrors
text already present in the supplied beats. The Gemini prompt likewise forbids
inventing facts.
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional

from motion_graphics.providers import ResponseCache, make_adapter
from motion_graphics.schemas import Resolution, Scene, Storyboard, VisualElement
from motion_graphics.validator import StoryboardValidationError, load_storyboard_text

_TITLE_RE = re.compile(r"^\s*(Law\s+\w+|[A-Z][A-Z\s]{3,})\b")


def _looks_like_title(text: str) -> bool:
    if not text:
        return False
    words = text.split()
    if _TITLE_RE.match(text):
        return True
    return len(words) <= 5 and not text.rstrip().endswith(".")


def build_offline_storyboard(
    beats: List[Dict],
    video_id: Optional[str] = None,
    video_duration: float = 0.0,
    fps: int = 30,
    width: int = 1080,
    height: int = 1920,
) -> Storyboard:
    """Deterministic minimal storyboard from beat metadata (offline/fallback)."""
    if not beats:
        # empty valid board (no-graphics result)
        return Storyboard(video_id=video_id, video_duration=video_duration, fps=fps,
                          resolution=Resolution(width=width, height=height))
    source_terms: List[str] = []
    scenes: List[Scene] = []
    for i, b in enumerate(beats):
        text = (b.get("text") or "").strip()
        if text:
            source_terms.append(text)
        start = float(b.get("start_time", 0.0) or 0.0)
        end = float(b.get("end_time", video_duration) or video_duration)
        if end <= start:
            end = start + 1.0
        el_id = f"el_{i:03d}_000"
        elements: List[VisualElement] = []
        if _looks_like_title(text):
            dur = min(max(end - start, 0.5), 3.0)
            elements.append(VisualElement(
                element_id=el_id, type="section_title", template="section_title",
                content=text, start=start, duration=dur,
                animation="fade_in", layout="center",
            ))
        scenes.append(Scene(
            scene_id=f"scene_{i:03d}", start=start, end=end,
            purpose="", emotional_intensity=3,
            visual_elements=elements,
        ))
    return Storyboard(
        schema_version="1.0", video_id=video_id, video_duration=video_duration,
        fps=fps, resolution=Resolution(width=width, height=height),
        source_reference=" ".join(source_terms), source_terms=source_terms,
        scenes=scenes,
    )


_DIRECTOR_SYSTEM = (
    "You are a documentary storytelling director. You receive narration beats "
    "and metadata. Return a single JSON object matching the Storyboard schema "
    "(schema_version, video_duration, fps, resolution{width,height}, "
    "source_reference, source_terms, scenes[] where each scene has scene_id, "
    "start, end, purpose, emotional_intensity, visual_elements[] each with "
    "element_id, type, template, content, start, duration, animation, layout). "
    "Rules: never invent facts, names, dates, quotes or stats not present in "
    "the supplied material; never rewrite narration; do not touch captions or "
    "audio. Use template 'minimal' with no visual_elements when no graphic is "
    "warranted. Use only templates from the allowed set."
)


def run_director(cfg, beats: List[Dict], meta: Dict) -> Storyboard:
    """Run the director via Gemini, falling back to the offline builder."""
    if not cfg.has_gemini:
        return build_offline_storyboard(beats, **meta)
    try:
        adapter = make_adapter("gemini", cfg)
        cache = ResponseCache(enabled=cfg.cache_enabled)
        user = _DIRECTOR_SYSTEM + "\n\nBEATS:\n" + repr(beats) + "\nMETA:\n" + repr(meta)
        key = ResponseCache.hash_key(_DIRECTOR_SYSTEM, user, cfg.gemini_model, "1.0")
        text = cache.get(key)
        if text is None:
            text = adapter.complete_json(_DIRECTOR_SYSTEM, user)
            cache.put(key, text)
        return load_storyboard_text(text)
    except (StoryboardValidationError, Exception) as exc:
        # Provider-offline / invalid output -> deterministic fallback.
        return build_offline_storyboard(beats, **meta)
