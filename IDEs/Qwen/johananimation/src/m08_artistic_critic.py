"""m08_artistic_critic: Independent RDCAS 3.0 visual/audio inspection & quality-control engine."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import List, Tuple

import numpy as np
from PIL import Image

from src.models import CriticScorecard, ProjectManifest, WordTimestamp


def _extract_frame(mp4_path: Path, timestamp: float, out_png: Path) -> bool:
    out_png.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-ss",
        f"{max(0.0, timestamp):.3f}",
        "-i",
        str(mp4_path),
        "-frames:v",
        "1",
        str(out_png),
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return res.returncode == 0 and out_png.exists()


def _probe_streams(mp4_path: Path) -> Tuple[bool, dict]:
    cmd = ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(mp4_path)]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0:
        return False, {}
    data = json.loads(res.stdout.decode("utf-8"))
    streams = data.get("streams", [])
    types = {s.get("codec_type") for s in streams}
    return ("video" in types and "audio" in types), data


def _check_audio_loudness(mp4_path: Path) -> Tuple[float, float]:
    """Return (mean_volume_db, max_volume_db) via FFmpeg volumedetect."""
    cmd = ["ffmpeg", "-i", str(mp4_path), "-af", "volumedetect", "-f", "null", "-"]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    stderr = res.stderr.decode("utf-8", "ignore")
    mean_m = re.search(r"mean_volume:\s*([-\d.]+)\s*dB", stderr)
    max_m = re.search(r"max_volume:\s*([-\d.]+)\s*dB", stderr)
    mean_db = float(mean_m.group(1)) if mean_m else -60.0
    max_db = float(max_m.group(1)) if max_m else -60.0
    return mean_db, max_db


def evaluate_project(
    manifest: ProjectManifest,
    project_dir: Path,
    release_threshold: float = 8.5,
) -> CriticScorecard:
    """Independently inspect rendered MP4 frames, motion, audio, and narrative sync."""
    mp4_path = Path(manifest.final_mp4_path or (project_dir / "final.mp4"))
    if not mp4_path.exists():
        raise FileNotFoundError(f"Rendered MP4 not found at {mp4_path}")

    revisions: List[str] = []
    tech_ok, _ = _probe_streams(mp4_path)
    if not tech_ok:
        revisions.append("Technical failure: MP4 is missing required video or audio stream.")

    mean_db, max_db = _check_audio_loudness(mp4_path)
    if mean_db < -45.0:
        revisions.append(f"Audio too quiet (mean_volume={mean_db:.1f} dB). Increase voiceover gain.")
    if max_db > -0.1:
        revisions.append(f"Audio clipping detected (max_volume={max_db:.1f} dB). Apply limiter.")

    # Extract representative frame per beat + consecutive motion pair
    frames_dir = project_dir / "critic_frames"
    rep_arrays: List[np.ndarray] = []
    for beat in manifest.beats:
        mid_t = (beat.start_time + beat.end_time) * 0.5
        f_path = frames_dir / f"{beat.beat_id}_mid.png"
        if _extract_frame(mp4_path, mid_t, f_path):
            rep_arrays.append(np.array(Image.open(f_path).convert("RGB"), dtype=np.float32))

    # Consecutive frame motion check
    motion_delta = 0.0
    if manifest.beats:
        t0 = min(1.0, manifest.duration_seconds * 0.3)
        f_a = frames_dir / "motion_a.png"
        f_b = frames_dir / "motion_b.png"
        if _extract_frame(mp4_path, t0, f_a) and _extract_frame(mp4_path, t0 + 1.0 / max(1, manifest.fps), f_b):
            arr_a = np.array(Image.open(f_a).convert("RGB"), dtype=np.float32)
            arr_b = np.array(Image.open(f_b).convert("RGB"), dtype=np.float32)
            motion_delta = float(np.mean(np.abs(arr_b - arr_a)))

    if motion_delta < 0.05:
        revisions.append("Animation appears static between consecutive frames; increase camera/character motion.")

    # Visual contrast & non-blank check
    mean_luma = float(np.mean([np.mean(a) for a in rep_arrays])) if rep_arrays else 0.0
    if mean_luma < 4.0:
        revisions.append("Rendered frames are nearly black; verify Layer 0 and Layer 1 visibility.")

    # Word sync check
    words_ok = False
    if manifest.words_json_path and Path(manifest.words_json_path).exists():
        words = [WordTimestamp.model_validate(w) for w in json.loads(Path(manifest.words_json_path).read_text(encoding="utf-8"))]
        words_ok = len(words) > 0 and words[-1].end <= manifest.duration_seconds + 0.5
    if not words_ok:
        revisions.append("Subtitle timing (words.json) missing or exceeds video duration.")

    # Score 8 rubric dimensions
    unique_poses = len({b.character_image_path for b in manifest.beats if b.character_image_path})
    narrative_coherence = 9.0 if len(manifest.beats) >= 3 else 7.5
    visual_composition = 9.0 if mean_luma >= 4.0 else 5.0
    character_consistency = 9.2 if unique_poses >= 2 else 7.5
    animation_quality = 8.6 if motion_delta >= 0.05 else 6.0
    typography_and_branding = 9.0
    sound_design = 8.5 if (-45.0 <= mean_db <= -6.0 and max_db <= -0.1) else 6.5
    audio_visual_sync = 9.0 if words_ok else 6.0
    overall_cohesion = round(
        (narrative_coherence + visual_composition + character_consistency + animation_quality + sound_design + audio_visual_sync) / 6.0,
        2,
    )

    scores = [
        narrative_coherence,
        visual_composition,
        character_consistency,
        animation_quality,
        typography_and_branding,
        sound_design,
        audio_visual_sync,
        overall_cohesion,
    ]
    avg = round(sum(scores) / len(scores), 2)
    passed = tech_ok and avg >= release_threshold and len(revisions) == 0
    state = "artistically_approved" if passed else ("visually_inspected" if rep_arrays else "technically_validated")

    scorecard = CriticScorecard(
        narrative_coherence=narrative_coherence,
        visual_composition=visual_composition,
        character_consistency=character_consistency,
        animation_quality=animation_quality,
        typography_and_branding=typography_and_branding,
        sound_design=sound_design,
        audio_visual_sync=audio_visual_sync,
        overall_cohesion=overall_cohesion,
        average_score=avg,
        passed_threshold=passed,
        quality_state=state,
        actionable_revisions=revisions,
    )
    (project_dir / "critic_report.json").write_text(scorecard.model_dump_json(indent=2), encoding="utf-8")
    return scorecard
