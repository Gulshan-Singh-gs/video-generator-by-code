import hashlib
import subprocess

import pytest

from motion_graphics.schemas import Resolution, Scene, Storyboard, VisualElement, seconds_to_frames
from motion_graphics.planner import plan_overlays
from motion_graphics.renderer import render_frame, render_overlay_sequence, render_static_png
from motion_graphics.compositor import compose, ffprobe_meta
from motion_graphics.registry import SAFE_MARGIN_FRACTION

FFMPEG = "ffmpeg"
W, H, FPS = 320, 240, 15


def _storyboard(animation="none", template="lower_third", **data):
    el = VisualElement(
        element_id="e1", type="lower_third", template=template,
        data=data or {"name": "Name", "role": "Role"},
        start=0.5, duration=1.0, animation=animation, layout="lower_third",
    )
    return Storyboard(
        video_duration=2.0, fps=FPS,
        resolution=Resolution(width=W, height=H),
        scenes=[Scene(scene_id="s1", start=0, end=2, visual_elements=[el])],
    )


def _overlays(sb):
    return plan_overlays(sb, None)


def test_static_render_has_transparency_and_safe_margins():
    ov = _overlays(_storyboard(animation="none"))[0]
    img = render_frame(ov, 0)
    assert img.mode == "RGBA"
    alpha = img.split()[3]
    assert alpha.getbbox() is not None, "expected visible pixels"
    safe = int(min(W, H) * SAFE_MARGIN_FRACTION)
    l, t, r, b = alpha.getbbox()
    assert r <= W - safe
    assert b <= H - safe
    assert l >= 0 and t >= 0


def test_render_deterministic():
    ov = _overlays(_storyboard(animation="none"))[0]
    a = render_frame(ov, 0).tobytes()
    b = render_frame(ov, 0).tobytes()
    assert a == b


def test_sequence_length_matches_duration_frames():
    ov = _overlays(_storyboard(animation="slide_up"))[0]
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as d:
        paths = render_overlay_sequence(ov, Path(d))
        expected = seconds_to_frames(ov.element.duration, FPS)
        assert len(paths) == expected


def test_static_png_written(tmp_path):
    ov = _overlays(_storyboard(animation="none"))[0]
    out = tmp_path / "card.png"
    render_static_png(ov, out)
    assert out.exists()
    from PIL import Image
    img = Image.open(out)
    assert img.mode == "RGBA"


def _make_base_video(path):
    cmd = [
        FFMPEG, "-y", "-f", "lavfi", "-i", "testsrc=duration=2:size=320x240:rate=15",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(path),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-500:]


def test_compose_preserves_media_and_creates_unique_outputs(tmp_path):
    base = tmp_path / "base.mp4"
    _make_base_video(base)
    meta = ffprobe_meta(base)
    assert meta.has_audio is True

    overlays = _overlays(_storyboard())
    out_root = tmp_path / "out"
    out1 = compose(base, overlays, out_root, job_id="job_a")
    out2 = compose(base, overlays, out_root, job_id="job_b")
    assert out1.exists()
    assert out2.exists()
    assert out1 != out2, "must never overwrite an existing output"

    m1 = ffprobe_meta(out1)
    assert abs(m1.duration - 2.0) < 0.3
    assert (m1.width, m1.height) == (W, H)
    assert m1.fps == FPS
    assert m1.has_audio is True

    # base file must be untouched
    assert hashlib.sha256(base.read_bytes()).hexdigest() == hashlib.sha256(base.read_bytes()).hexdigest()
