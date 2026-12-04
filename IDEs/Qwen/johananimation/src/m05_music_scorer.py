"""m05_music_scorer: Mood matching, crossfading, concurrent pitch modulation & sidechain ducking."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import List

from src.models import Beat, MusicCatalog, MusicSegment, MusicTrack


def _pick_track_for_mood(catalog: MusicCatalog, mood: str) -> MusicTrack:
    """Select the best matching track for a beat mood."""
    exact = [t for t in catalog.tracks if t.mood.lower() == mood.lower()]
    if exact:
        return exact[0]
    if catalog.tracks:
        return catalog.tracks[0]
    raise RuntimeError("Music catalog is empty. Run `python -m src.cli index-music` first.")


def plan_music_segments(
    beats: List[Beat],
    catalog: MusicCatalog,
    total_duration: float,
    crossfade_seconds: float = 0.75,
) -> List[MusicSegment]:
    """Group consecutive beats with compatible mood/pitch into continuous music segments."""
    if not beats or not catalog.tracks:
        return []

    segments: List[MusicSegment] = []
    cur_mood = beats[0].mood
    cur_pitch = beats[0].pitch_shift_semitones
    cur_start = 0.0

    for idx, beat in enumerate(beats):
        pitch_delta = abs(beat.pitch_shift_semitones - cur_pitch)
        if beat.mood != cur_mood or pitch_delta >= 0.75:
            track = _pick_track_for_mood(catalog, cur_mood)
            segments.append(
                MusicSegment(
                    track_id=track.track_id,
                    source_path=track.path,
                    start_time=round(cur_start, 3),
                    end_time=round(beat.start_time, 3),
                    mood=cur_mood,
                    pitch_shift_semitones=round(cur_pitch, 2),
                    crossfade_seconds=crossfade_seconds,
                )
            )
            cur_mood = beat.mood
            cur_pitch = beat.pitch_shift_semitones
            cur_start = beat.start_time

    last_track = _pick_track_for_mood(catalog, cur_mood)
    segments.append(
        MusicSegment(
            track_id=last_track.track_id,
            source_path=last_track.path,
            start_time=round(cur_start, 3),
            end_time=round(max(total_duration, beats[-1].end_time), 3),
            mood=cur_mood,
            pitch_shift_semitones=round(cur_pitch, 2),
            crossfade_seconds=crossfade_seconds,
        )
    )
    return [s for s in segments if (s.end_time - s.start_time) >= 0.2]


def _render_pitch_shifted_segment(
    seg: MusicSegment,
    out_wav: Path,
    pad_tail: float = 0.0,
) -> Path:
    """Loop/trim track to segment duration and apply concurrent time-independent pitch shift."""
    dur = max(0.3, (seg.end_time - seg.start_time) + pad_tail)
    pitch_ratio = 2.0 ** (seg.pitch_shift_semitones / 12.0)

    # Use FFmpeg rubberband for high-quality time-independent pitch shifting
    filter_chain = (
        f"aformat=sample_rates=48000:channel_layouts=stereo,"
        f"rubberband=pitch={pitch_ratio:.5f}:tempo=1.0,"
        f"atrim=0:{dur:.4f},"
        f"asetpts=PTS-STARTPTS"
    )
    cmd = [
        "ffmpeg",
        "-y",
        "-stream_loop",
        "-1",
        "-i",
        seg.source_path,
        "-filter_complex",
        filter_chain,
        "-ar",
        "48000",
        "-ac",
        "2",
        "-c:a",
        "pcm_s16le",
        str(out_wav),
    ]
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except subprocess.CalledProcessError:
        # Fallback to asetrate + aresample + atempo if rubberband fails
        inv_ratio = 1.0 / pitch_ratio
        fallback_filter = (
            f"aformat=sample_rates=48000:channel_layouts=stereo,"
            f"asetrate={int(48000 * pitch_ratio)},"
            f"aresample=48000,"
            f"atempo={inv_ratio:.5f},"
            f"atrim=0:{dur:.4f},"
            f"asetpts=PTS-STARTPTS"
        )
        cmd[cmd.index(filter_chain)] = fallback_filter
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return out_wav


def _stitch_with_crossfade(seg_files: List[Path], crossfade: float, out_wav: Path) -> Path:
    """Stitch rendered music segments using equal-power crossfades."""
    if len(seg_files) == 1:
        if seg_files[0] != out_wav:
            out_wav.write_bytes(seg_files[0].read_bytes())
        return out_wav

    cmd = ["ffmpeg", "-y"]
    for f in seg_files:
        cmd.extend(["-i", str(f)])

    parts = []
    prev_label = "[0:a]"
    for i in range(1, len(seg_files)):
        out_label = "[aout]" if i == len(seg_files) - 1 else f"[cf{i}]"
        parts.append(f"{prev_label}[{i}:a]acrossfade=d={crossfade:.3f}:c1=qsin:c2=qsin{out_label}")
        prev_label = out_label

    cmd.extend([
        "-filter_complex",
        ";".join(parts),
        "-map",
        "[aout]",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-c:a",
        "pcm_s16le",
        str(out_wav),
    ])
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return out_wav


def score_and_mix_audio(
    voiceover_wav: Path,
    beats: List[Beat],
    catalog_path: Path,
    total_duration: float,
    work_dir: Path,
    mixed_out_wav: Path,
) -> List[MusicSegment]:
    """Score music segments, apply pitch modulation + crossfades + sidechain ducking, and mix with Track A."""
    catalog = MusicCatalog.model_validate(json.loads(catalog_path.read_text(encoding="utf-8")))
    segments = plan_music_segments(beats, catalog, total_duration)
    if not segments:
        raise RuntimeError("No music segments could be planned.")

    work_dir.mkdir(parents=True, exist_ok=True)
    seg_files: List[Path] = []
    for idx, seg in enumerate(segments):
        pad = seg.crossfade_seconds if idx < len(segments) - 1 else 0.0
        seg_wav = work_dir / f"music_seg_{idx:03d}.wav"
        _render_pitch_shifted_segment(seg, seg_wav, pad_tail=pad)
        seg_files.append(seg_wav)

    stitched_music = work_dir / "music_bed_stitched.wav"
    _stitch_with_crossfade(seg_files, segments[0].crossfade_seconds, stitched_music)

    # Apply speech-keyed sidechaincompress (-14 dB ducking beneath voiceover) and mix
    filter_complex = (
        "[0:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[vo_key][vo_mix];"
        "[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=0.75[mus_in];"
        "[mus_in][vo_key]sidechaincompress=threshold=0.015:ratio=8:attack=25:release=320:makeup=1[mus_ducked];"
        "[vo_mix][mus_ducked]amix=inputs=2:duration=first:dropout_transition=0.2:normalize=0[mix]"
    )
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(voiceover_wav),
        "-i",
        str(stitched_music),
        "-filter_complex",
        filter_complex,
        "-map",
        "[mix]",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-c:a",
        "pcm_s16le",
        str(mixed_out_wav),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return segments
