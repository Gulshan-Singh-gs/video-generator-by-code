"""FFmpeg compositor: combines overlay assets over an existing video.

- Reads the CSV video read-only.
- Writes only to a dedicated motion-graphics output directory, never over an
  existing file (unique naming).
- Preserves source resolution, FPS, duration, and the original audio stream.
- Composites overlays only when explicitly invoked via this subsystem.
"""
from __future__ import annotations

import json
import subprocess
import uuid
from pathlib import Path
from typing import List, Optional

from motion_graphics.renderer import render_overlay_sequence, render_static_png, make_canvas
from motion_graphics.schemas import RenderOverlay, seconds_to_frames

FFMPEG = "ffmpeg"
FFPROBE = "ffprobe"


class CompositorError(RuntimeError):
    pass


class MediaMeta:
    def __init__(self, duration: float, width: int, height: int, fps: int, has_audio: bool):
        self.duration = duration
        self.width = width
        self.height = height
        self.fps = fps
        self.has_audio = has_audio


def ffprobe_meta(path: Path) -> MediaMeta:
    if not path.exists():
        raise CompositorError(f"missing base video: {path}")
    cmd = [FFPROBE, "-v", "error", "-print_format", "json",
           "-show_streams", "-show_format", str(path)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise CompositorError(f"ffprobe failed: {r.stderr[-500:]}")
    data = json.loads(r.stdout)
    duration = 0.0
    width = height = fps = 0
    has_audio = False
    fmt_dur = float(data.get("format", {}).get("duration") or 0)
    for st in data.get("streams", []):
        if st.get("codec_type") == "video":
            width = int(st.get("width") or 0)
            height = int(st.get("height") or 0)
            fps_r = st.get("avg_frame_rate") or st.get("r_frame_rate") or "0/1"
            try:
                num, den = fps_r.split("/")
                fps = int(round(float(num) / max(1, float(den))))
            except Exception:
                fps = 30
            duration = float(st.get("duration") or fmt_dur or 0)
        elif st.get("codec_type") == "audio":
            has_audio = True
    if not (width and height and duration):
        raise CompositorError("could not determine base video properties")
    return MediaMeta(duration, width, height, max(1, fps), has_audio)


def new_job_id(prefix: str = "job") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


def unique_output_path(directory: Path, stem: str, suffix: str = ".mp4") -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    first = directory / f"{stem}{suffix}"
    if not first.exists():
        return first
    i = 1
    while True:
        cand = directory / f"{stem}_{i}{suffix}"
        if not cand.exists():
            return cand
        i += 1


def _prepare_overlay_input(overlay: RenderOverlay, workdir: Path, fps: int, duration: float) -> tuple:
    """Render overlay asset(s); return (input_args, kind)."""
    el = overlay.element
    if overlay.template == "image_parallax":
        src = (el.data or {}).get("image", "")
        if not src:
            raise CompositorError("image_parallax requires data.image path")
        seq_dir = workdir / f"{el.element_id}_par"
        paths = _render_parallax_sequence(overlay, Path(src), seq_dir, fps)
        return (["-stream_loop", "-1", "-framerate", str(fps), "-i",
                 str(seq_dir / "seq_%05d.png")], "seq")
    if overlay.animation != "none":
        seq_dir = workdir / el.element_id
        render_overlay_sequence(overlay, seq_dir, "seq")
        return (["-stream_loop", "-1", "-framerate", str(fps), "-i",
                 str(seq_dir / "seq_%05d.png")], "seq")
    card = workdir / f"{el.element_id}_card.png"
    render_static_png(overlay, card)
    return (["-loop", "1", "-framerate", str(fps), "-t", f"{duration:.3f}", "-i", str(card)], "static")


def _render_parallax_sequence(overlay: RenderOverlay, src: Path, out_dir: Path, fps: int) -> List[Path]:
    from PIL import Image
    if not src.exists():
        raise CompositorError(f"parallax source missing: {src}")
    im = Image.open(src).convert("RGB")
    W, H = overlay.canvas_width, overlay.canvas_height
    # cover-fit
    ir, iw = im.size
    scale = max(W / iw, H / ir)
    nw, nh = int(iw * scale), int(ir * scale)
    im = im.resize((nw, nh), Image.LANCZOS)
    max_shift = min(40, int(nw * 0.02))
    n = max(1, seconds_to_frames(overlay.element.duration, fps))
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for i in range(n):
        p = i / max(1, n - 1)
        shift = int((p - 0.5) * 2 * max_shift)
        x = (nw - W) // 2 + shift
        x = max(0, min(x, nw - W))
        y = (nh - H) // 2
        crop = im.crop((x, y, x + W, y + H))
        frame = make_canvas(W, H)
        frame.paste(crop, (0, 0))
        path = out_dir / f"seq_{i:05d}.png"
        frame.save(path)
        paths.append(path)
    return paths


def compose(
    base_video: Path,
    overlays: List[RenderOverlay],
    out_root: Path,
    job_id: Optional[str] = None,
) -> Path:
    """Composite overlays over base_video; returns the new unique output path."""
    meta = ffprobe_meta(base_video)
    job = job_id or new_job_id()
    workdir = out_root / job
    workdir.mkdir(parents=True, exist_ok=True)

    inputs = ["-i", str(base_video)]
    filters = []
    prev = "[0:v]"
    for idx, ov in enumerate(overlays):
        in_args, kind = _prepare_overlay_input(ov, workdir, meta.fps, meta.duration)
        inputs.extend(in_args)
        i_label = f"[{idx + 1}:v]"
        scaled = f"[s{idx}]"
        filters.append(f"{i_label}scale={meta.width}:{meta.height}{scaled}")
        nxt = f"[v{idx + 1}]"
        start, end = ov.element.start, ov.element.start + ov.element.duration
        filters.append(
            f"{prev}{scaled}overlay=0:0:enable='between(t,{start:.3f},{end:.3f})'{nxt}"
        )
        prev = nxt

    filters.append(f"{prev}format=yuv420p[vout]")
    filter_complex = ";".join(filters)

    cmd = [FFMPEG, "-y"]
    cmd += inputs
    cmd += ["-filter_complex", filter_complex, "-map", "[vout]"]
    if meta.has_audio:
        cmd += ["-map", "0:a?"]
    cmd += [
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p",
    ]
    if meta.has_audio:
        cmd += ["-c:a", "aac", "-b:a", "192k"]
    cmd += ["-movflags", "+faststart", "-shortest"]

    stem = base_video.stem
    out_path = unique_output_path(out_root / job, f"{stem}_motion_preview")
    cmd.append(str(out_path))

    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    if r.returncode != 0:
        pretty_cmd = " ".join(str(x) for x in cmd)
        raise CompositorError(
            f"ffmpeg composition failed (rc={r.returncode})\nCMD: {pretty_cmd}\nSTDERR:\n{r.stderr}"
        )
    if not out_path.exists():
        raise CompositorError("ffmpeg reported success but output missing")
    return out_path
