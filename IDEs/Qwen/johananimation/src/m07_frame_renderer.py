"""m07_frame_renderer: Headless Playwright seek(t) screenshot pipe -> FFmpeg stdin + audio mux -> MP4."""

from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path
from typing import Optional

from playwright.sync_api import sync_playwright

from src.models import AmplitudeEnvelope, ProjectManifest


def render_project_to_mp4(
    manifest: ProjectManifest,
    output_mp4: Optional[Path] = None,
    max_seconds: Optional[float] = None,
) -> Path:
    """Deterministically seek frame-by-frame in headless Chromium and pipe PNG frames to FFmpeg."""
    if not manifest.bundle_html_path or not Path(manifest.bundle_html_path).exists():
        raise FileNotFoundError("Compositor bundle index.html not found. Run `build` first.")
    if not manifest.mixed_audio_wav_path or not Path(manifest.mixed_audio_wav_path).exists():
        raise FileNotFoundError("Mixed audio WAV not found. Run `build` first.")

    bundle_uri = Path(manifest.bundle_html_path).resolve().as_uri()
    audio_path = Path(manifest.mixed_audio_wav_path).resolve()
    out_path = (output_mp4 or Path(manifest.final_mp4_path or "final.mp4")).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    amplitude = AmplitudeEnvelope(hop_seconds=1.0 / manifest.fps, duration_seconds=manifest.duration_seconds)
    if manifest.amplitude_json_path and Path(manifest.amplitude_json_path).exists():
        amplitude = AmplitudeEnvelope.model_validate(
            json.loads(Path(manifest.amplitude_json_path).read_text(encoding="utf-8"))
        )

    render_duration = manifest.duration_seconds
    if max_seconds is not None:
        render_duration = min(render_duration, max_seconds)
    total_frames = max(1, int(math.ceil(render_duration * manifest.fps)))

    ffmpeg_cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "image2pipe",
        "-vcodec",
        "png",
        "-r",
        str(manifest.fps),
        "-i",
        "-",
        "-i",
        str(audio_path),
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        "-shortest",
        str(out_path),
    ]

    ffmpeg_proc = subprocess.Popen(
        ffmpeg_cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                page = browser.new_page(
                    viewport={"width": manifest.width, "height": manifest.height},
                    device_scale_factor=1,
                )
                page.goto(bundle_uri, wait_until="load")
                page.wait_for_function("typeof window.seek === 'function'")

                vals = amplitude.values
                for frame_idx in range(total_frames):
                    t = frame_idx / float(manifest.fps)
                    amp = float(vals[min(frame_idx, len(vals) - 1)]) if vals else 0.0
                    page.evaluate("([t, amp]) => window.seek(t, amp)", [t, amp])
                    png_bytes = page.screenshot(type="png")
                    assert ffmpeg_proc.stdin is not None
                    ffmpeg_proc.stdin.write(png_bytes)
            finally:
                browser.close()
    finally:
        if ffmpeg_proc.stdin:
            ffmpeg_proc.stdin.close()

    _, stderr_data = ffmpeg_proc.communicate()
    if ffmpeg_proc.returncode != 0:
        raise RuntimeError(f"FFmpeg render failed (code {ffmpeg_proc.returncode}):\n{stderr_data.decode('utf-8', 'ignore')}")

    return out_path
