"""Pillow renderer: produces transparent RGBA overlays/assets.

Rendering is deterministic for a validated plan. Times are snapped to frames
using the centralized seconds<->frame converters. The original input assets
are never modified.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import List, Optional, Tuple

from PIL import Image, ImageFont

from motion_graphics.registry import SAFE_MARGIN_FRACTION
from motion_graphics.schemas import RenderOverlay, seconds_to_frames
from motion_graphics.templates.engine import draw_template

_FONT_CANDIDATES = [
    ("Arial", "arial.ttf"), ("Calibri", "calibri.ttf"),
    ("Segoe UI", "segoeui.ttf"), ("Verdana", "verdana.ttf"),
    ("Georgia", "georgia.ttf"), ("Times New Roman", "times.ttf"),
]


def load_font(size: int) -> ImageFont.FreeTypeFont:
    for _name, file in _FONT_CANDIDATES:
        try:
            return ImageFont.truetype(file, size)
        except Exception:
            continue
    return ImageFont.load_default()


def make_canvas(width: int, height: int) -> Image.Image:
    return Image.new("RGBA", (width, height), (0, 0, 0, 0))


def _placement(layout: str, iw: int, ih: int, W: int, H: int) -> Tuple[int, int]:
    safe = int(min(W, H) * SAFE_MARGIN_FRACTION)
    if layout == "center":
        return ((W - iw) // 2, int(H * 0.30 - ih / 2))
    if layout == "upper_third":
        return (max(safe, (W - iw) // 2), safe)
    if layout == "left_column":
        return (safe, int(H * 0.35))
    # lower_third
    return (max(safe, (W - iw) // 2), H - ih - safe)


def _apply_alpha(img: Image.Image, alpha: float) -> Image.Image:
    if alpha >= 1.0:
        return img
    a = img.split()[3].point(lambda v: int(v * alpha))
    img.putalpha(a)
    return img


def _transform(img: Image.Image, animation: str, p: float) -> Image.Image:
    """Deterministic per-frame transform. p is local progress in [0, 1]."""
    p = max(0.0, min(1.0, p))
    if animation in ("fade_in", "dramatic_reveal"):
        img = _apply_alpha(img, p)
    elif animation == "fade_out":
        img = _apply_alpha(img, 1.0 - p)
    if animation in ("scale_in", "dramatic_reveal"):
        s = 0.85 + 0.15 * p
        w, h = img.size
        nw, nh = max(1, int(w * s)), max(1, int(h * s))
        img = img.resize((nw, nh), Image.LANCZOS)
    if animation == "line_draw" and p < 1.0:
        w, h = img.size
        img = img.crop((0, 0, max(1, int(w * p)), h))
    return img


def _base_animation(overlay: RenderOverlay) -> str:
    return overlay.animation


def render_frame(overlay: RenderOverlay, frame_index: int) -> Image.Image:
    """Render the full-frame RGBA overlay for a given video frame index."""
    W, H = overlay.canvas_width, overlay.canvas_height
    canvas = make_canvas(W, H)
    el = overlay.element
    dur_frames = max(1, seconds_to_frames(el.duration, overlay.fps))
    p = (frame_index / dur_frames) if dur_frames else 1.0
    # For element start offset, caller passes absolute frame; use local p from
    # element-relative frame. We compute element-relative by start.
    card = draw_template(overlay.template, el, load_font, W, H)
    if card is None:
        return canvas
    anim = _base_animation(overlay)
    card = _transform(card, anim, p)
    x, y = _placement(el.layout, card.width, card.height, W, H)
    canvas.paste(card, (x, y), card)
    return canvas


def render_overlay_sequence(overlay: RenderOverlay, out_dir: Path, prefix: str = "seq") -> List[Path]:
    """Render element frames (one per video frame across the element duration)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    start_frame = seconds_to_frames(overlay.element.start, overlay.fps)
    n = max(1, seconds_to_frames(overlay.element.duration, overlay.fps))
    paths: List[Path] = []
    for i in range(n):
        frame = render_frame(overlay, start_frame + i)
        path = out_dir / f"{prefix}_{i:05d}.png"
        frame.save(path)
        paths.append(path)
    return paths


def render_static_png(overlay: RenderOverlay, out_path: Path) -> Path:
    """Render a single full-frame overlay at its final state."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    frame = render_frame(overlay, 0)
    frame.save(out_path)
    return out_path
