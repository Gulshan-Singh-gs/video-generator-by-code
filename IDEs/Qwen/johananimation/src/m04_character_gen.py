"""m04_character_gen: Pollinations + Perchance Playwright backend + local alpha cutout."""

from __future__ import annotations

import io
import urllib.parse
from pathlib import Path
from typing import Dict, List

import httpx
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from src.models import Beat, CharacterBible

POLLINATIONS_BASE = "https://image.pollinations.ai/prompt"
PERCHANCE_URL = "https://perchance.org/ai-text-to-image-generator"


def chromakey_to_rgba(img: Image.Image, tolerance: float = 0.22) -> Image.Image:
    """Remove solid chroma-green (#00FF00) background with soft edge anti-aliasing and spill suppression."""
    rgba = img.convert("RGBA")
    arr = np.array(rgba, dtype=np.float32) / 255.0
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]

    # Green dominance metric: high green relative to max(red, blue)
    max_rb = np.maximum(r, b)
    green_excess = g - max_rb
    # Alpha = 1 where not green, 0 where strongly green
    alpha = np.clip(1.0 - (green_excess - 0.05) / max(0.05, tolerance), 0.0, 1.0)
    # Despill green channel on semi-transparent fringe
    arr[..., 1] = np.minimum(g, max_rb + 0.04)
    arr[..., 3] = arr[..., 3] * alpha

    out = Image.fromarray((np.clip(arr, 0.0, 1.0) * 255.0).astype(np.uint8), mode="RGBA")
    return out


def isolate_alpha_cutout(
    raw_img: Image.Image,
    method: str = "auto",
    chromakey_tolerance: float = 0.22,
) -> Image.Image:
    """Isolate character onto transparent RGBA channel via local CPU rembg or chromakey."""
    if raw_img.mode == "RGBA":
        alpha_extrema = raw_img.getchannel("A").getextrema()
        if alpha_extrema[0] < 250:
            return raw_img

    if method in ("auto", "rembg"):
        try:
            from rembg import new_session, remove

            buf = io.BytesIO()
            raw_img.convert("RGB").save(buf, format="PNG")
            session = new_session("u2netp")
            out_bytes = remove(buf.getvalue(), session=session)
            return Image.open(io.BytesIO(out_bytes)).convert("RGBA")
        except Exception:
            if method == "rembg":
                raise

    return chromakey_to_rgba(raw_img, tolerance=chromakey_tolerance)


def _generate_pollinations(
    prompt: str,
    bible: CharacterBible,
    timeout: float = 45.0,
) -> Image.Image:
    """Backend A: Pollinations AI HTTP API with fixed seed and enhance=false."""
    encoded = urllib.parse.quote(prompt, safe="")
    params = {
        "model": bible.pollinations_model,
        "seed": str(bible.locked_seed),
        "width": str(bible.width),
        "height": str(bible.height),
        "enhance": "true" if bible.enhance else "false",
        "nologo": "true",
    }
    url = f"{POLLINATIONS_BASE}/{encoded}"
    with httpx.Client(timeout=timeout, follow_redirects=True) as client:
        resp = client.get(url, params=params)
        resp.raise_for_status()
        return Image.open(io.BytesIO(resp.content)).convert("RGB")


def _generate_perchance_playwright(
    prompt: str,
    bible: CharacterBible,
    timeout_ms: int = 60000,
) -> Image.Image:
    """Backend B: Playwright automation targeting Perchance image generator."""
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            page.goto(PERCHANCE_URL, wait_until="domcontentloaded", timeout=timeout_ms)

            # Perchance embeds generator inside an iframe or direct controls
            target = page.frame_locator("iframe").first
            desc_box = target.locator("textarea, input[type='text']").first
            desc_box.wait_for(state="visible", timeout=20000)
            desc_box.fill(prompt)

            neg_boxes = target.locator("textarea, input[placeholder*='anti'], input[placeholder*='negative']")
            if neg_boxes.count() > 1:
                neg_boxes.nth(1).fill(bible.negative_prompt)

            gen_btn = target.locator("button:has-text('Generate')").first
            gen_btn.click()

            img_el = target.locator("img[src^='data:image'], img[src^='blob:'], img[src*='perchance']").first
            img_el.wait_for(state="visible", timeout=timeout_ms)
            src = img_el.get_attribute("src") or ""
            if src.startswith("data:image"):
                import base64

                _, b64 = src.split(",", 1)
                return Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGB")
            raw_bytes = img_el.screenshot()
            return Image.open(io.BytesIO(raw_bytes)).convert("RGB")
        finally:
            browser.close()


def render_procedural_character(expression: str, width: int = 768, height: int = 1024) -> Image.Image:
    """Deterministic procedural anime-noir bust silhouette for offline/mock rendering."""
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    cx = width // 2
    # Shoulders & high-collar coat
    coat_pts = [
        (int(width * 0.14), height),
        (int(width * 0.22), int(height * 0.63)),
        (int(width * 0.37), int(height * 0.56)),
        (cx, int(height * 0.60)),
        (int(width * 0.63), int(height * 0.56)),
        (int(width * 0.78), int(height * 0.63)),
        (int(width * 0.86), height),
    ]
    draw.polygon(coat_pts, fill=(14, 16, 22, 255), outline=(65, 72, 92, 255))

    # High collar lapels
    draw.polygon(
        [(int(width * 0.36), int(height * 0.56)), (int(width * 0.43), int(height * 0.48)), (cx, int(height * 0.63))],
        fill=(22, 25, 34, 255),
        outline=(95, 110, 140, 255),
    )
    draw.polygon(
        [(int(width * 0.64), int(height * 0.56)), (int(width * 0.57), int(height * 0.48)), (cx, int(height * 0.63))],
        fill=(22, 25, 34, 255),
        outline=(95, 110, 140, 255),
    )

    # Neck
    draw.rectangle(
        [cx - int(width * 0.055), int(height * 0.44), cx + int(width * 0.055), int(height * 0.58)],
        fill=(28, 30, 38, 255),
    )

    # Head silhouette
    head_box = [cx - int(width * 0.145), int(height * 0.19), cx + int(width * 0.145), int(height * 0.47)]
    draw.ellipse(head_box, fill=(24, 26, 34, 255), outline=(110, 125, 155, 255), width=3)

    # Stylized silver-gray hair sweep
    hair_pts = [
        (cx - int(width * 0.16), int(height * 0.30)),
        (cx - int(width * 0.15), int(height * 0.17)),
        (cx - int(width * 0.02), int(height * 0.13)),
        (cx + int(width * 0.15), int(height * 0.18)),
        (cx + int(width * 0.16), int(height * 0.31)),
        (cx + int(width * 0.06), int(height * 0.24)),
        (cx - int(width * 0.04), int(height * 0.28)),
    ]
    draw.polygon(hair_pts, fill=(138, 146, 165, 255), outline=(195, 205, 225, 255))

    # Expression-coded glowing eyes
    eye_color = {
        "intense": (212, 175, 55, 240),
        "analytical": (74, 158, 255, 235),
        "smirk": (212, 175, 55, 230),
        "ominous": (185, 65, 75, 235),
    }.get(expression, (180, 200, 225, 220))

    eye_h = 8 if expression in ("analytical", "intense") else 11
    eye_y = int(height * 0.325)
    for side in (-1, 1):
        ex = cx + side * int(width * 0.055)
        draw.ellipse([ex - 16, eye_y - eye_h // 2, ex + 16, eye_y + eye_h // 2], fill=eye_color)

    # Subtle obsidian rim glow
    rim = img.filter(ImageFilter.GaussianBlur(radius=1.2))
    return Image.alpha_composite(rim, img)


IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}


def _soft_obsidian_frame_cutout(img: Image.Image, target_w: int = 768, target_h: int = 1024) -> Image.Image:
    """Fallback for real-scene character art when rembg is unavailable: center-crop & feathered obsidian edge."""
    rgba = img.convert("RGBA")
    # Fit/crop to portrait aspect
    src_w, src_h = rgba.size
    target_ratio = target_w / float(target_h)
    src_ratio = src_w / float(src_h)
    if src_ratio > target_ratio:
        new_w = int(src_h * target_ratio)
        left = (src_w - new_w) // 2
        rgba = rgba.crop((left, 0, left + new_w, src_h))
    else:
        new_h = int(src_w / target_ratio)
        top = max(0, (src_h - new_h) // 4)
        rgba = rgba.crop((0, top, src_w, top + new_h))
    rgba = rgba.resize((target_w, target_h), Image.Resampling.LANCZOS)

    # Radial/edge feather mask so character blends cleanly into obsidian Layer 0
    y, x = np.ogrid[:target_h, :target_w]
    nx = (x - target_w * 0.5) / (target_w * 0.48)
    ny = (y - target_h * 0.45) / (target_h * 0.50)
    dist = np.sqrt(nx * nx + ny * ny)
    alpha = np.clip((1.05 - dist) / 0.35, 0.0, 1.0)
    arr = np.array(rgba, dtype=np.float32)
    arr[..., 3] = arr[..., 3] * alpha
    return Image.fromarray(arr.astype(np.uint8), mode="RGBA")


def _select_local_pose_files(pose_dir: Path, beats: List[Beat]) -> Dict[int, Path]:
    """Deterministically assign distinct local pose images to each beat."""
    files = [
        p for p in sorted(pose_dir.iterdir())
        if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
    ]
    if not files:
        raise FileNotFoundError(f"No character pose images found in {pose_dir}")

    # Prefer semantic filename matches first, then cycle through remaining poses per beat
    keyword_map = {
        "smirk": ("grin", "smirk"),
        "neutral": ("fullbody", "full"),
        "intense": ("disturbing", "thumb", "patrik"),
        "analytical": ("johan-4", "johan1", "in-monster"),
    }

    used: set[Path] = set()
    assigned: Dict[int, Path] = {}
    for beat in beats:
        kws = keyword_map.get(beat.expression, ())
        picked = None
        for kw in kws:
            for f in files:
                if kw in f.name.lower() and f not in used:
                    picked = f
                    break
            if picked is not None:
                break
        if picked is None:
            for f in files:
                if f not in used:
                    picked = f
                    break
        if picked is None:
            picked = files[beat.index % len(files)]
        used.add(picked)
        assigned[beat.index] = picked
    return assigned


def generate_characters_for_beats(
    beats: List[Beat],
    bible: CharacterBible,
    assets_dir: Path,
    mock: bool = False,
) -> List[Beat]:
    """Generate/cache transparent character PNGs per beat (local_poses, Pollinations, Perchance, or procedural)."""
    assets_dir.mkdir(parents=True, exist_ok=True)
    updated_beats: List[Beat] = []

    # Local Poses mode: showcase real poses from pose_dir across beats
    if bible.backend_preference == "local_poses" and bible.pose_dir:
        pose_path = Path(bible.pose_dir)
        if pose_path.exists():
            pose_map = _select_local_pose_files(pose_path, beats)
            for beat in beats:
                src_pose = pose_map[beat.index]
                out_path = assets_dir / f"pose_{beat.index:03d}_{src_pose.stem}.png"
                if not out_path.exists():
                    raw = Image.open(src_pose).convert("RGB")
                    if bible.matting_method in ("auto", "rembg"):
                        try:
                            cutout = isolate_alpha_cutout(raw, method="rembg")
                        except Exception:
                            cutout = _soft_obsidian_frame_cutout(raw, bible.width, bible.height)
                    else:
                        cutout = _soft_obsidian_frame_cutout(raw, bible.width, bible.height)
                    cutout.save(out_path, format="PNG")
                updated_beats.append(beat.model_copy(update={"character_image_path": str(out_path)}))
            return updated_beats

    cache: Dict[str, Path] = {}
    for beat in beats:
        expr = beat.expression or "neutral"
        if expr not in cache:
            out_path = assets_dir / f"char_{bible.character_id}_{expr}.png"
            if not out_path.exists():
                if mock or bible.backend_preference == "procedural":
                    cutout = render_procedural_character(expr, bible.width, bible.height)
                else:
                    try:
                        if bible.backend_preference == "perchance":
                            raw = _generate_perchance_playwright(beat.character_prompt, bible)
                        else:
                            raw = _generate_pollinations(beat.character_prompt, bible)
                        cutout = isolate_alpha_cutout(
                            raw,
                            method=bible.matting_method,
                            chromakey_tolerance=bible.chromakey_tolerance,
                        )
                    except Exception:
                        cutout = render_procedural_character(expr, bible.width, bible.height)
                cutout.save(out_path, format="PNG")
            cache[expr] = out_path

        updated_beats.append(beat.model_copy(update={"character_image_path": str(cache[expr])}))

    return updated_beats
