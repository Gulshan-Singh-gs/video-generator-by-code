"""Regression baseline: the alternative (base) video is unchanged by the
subsystem, and outputs are written to a separate directory with unique names.
"""
import hashlib
import subprocess

from motion_graphics.schemas import Resolution, Scene, Storyboard, VisualElement
from motion_graphics.planner import plan_overlays
from motion_graphics.compositor import compose, ffprobe_meta

FFMPEG = "ffmpeg"


def _make_base(path):
    subprocess.run([
        FFMPEG, "-y", "-f", "lavfi", "-i", "testsrc=duration=2:size=320x240:rate=15",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(path),
    ], check=True, capture_output=True)


def test_base_video_unchanged_after_compose(tmp_path):
    base = tmp_path / "base.mp4"
    _make_base(base)
    baseline_hash = hashlib.sha256(base.read_bytes()).hexdigest()
    baseline_meta = ffprobe_meta(base)

    el = VisualElement(
        element_id="e1", type="lower_third", template="lower_third",
        data={"name": "N", "role": "R"},
        start=0.5, duration=1.0, animation="none", layout="lower_third",
    )
    sb = Storyboard(
        video_duration=2.0, fps=15,
        resolution=Resolution(width=320, height=240),
        scenes=[Scene(scene_id="s", start=0, end=2, visual_elements=[el])],
    )
    overlays = plan_overlays(sb, None)
    out = compose(base, overlays, tmp_path / "out", job_id="job_a")

    # base bit-for-bit identical
    assert hashlib.sha256(base.read_bytes()).hexdigest() == baseline_hash
    # base media properties unchanged
    after = ffprobe_meta(base)
    assert (after.width, after.height) == (baseline_meta.width, baseline_meta.height)
    assert after.fps == baseline_meta.fps
    # output is separate + not equal to base
    assert out != base
    assert out.parent != base.parent
