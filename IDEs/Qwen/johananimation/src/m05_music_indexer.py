"""m05_music_indexer: Scans assets/music/ -> music_catalog.json (mood, BPM, key, RMS)."""

from __future__ import annotations

import math
import subprocess
import tempfile
from pathlib import Path
from typing import List, Tuple

import numpy as np
import soundfile as sf

from src.models import MusicCatalog, MusicTrack

AUDIO_EXTENSIONS = {".wav", ".mp3", ".flac", ".ogg", ".m4a"}
NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def _load_audio_mono(path: Path) -> Tuple[np.ndarray, int]:
    """Load any supported audio file as mono float32 numpy array."""
    try:
        data, sr = sf.read(str(path), dtype="float32")
        if data.ndim > 1:
            data = np.mean(data, axis=1)
        return data, int(sr)
    except Exception:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp_path = Path(tmp.name)
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(path), "-ac", "1", "-ar", "44100", str(tmp_path)],
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            data, sr = sf.read(str(tmp_path), dtype="float32")
            return data, int(sr)
        finally:
            tmp_path.unlink(missing_ok=True)


def _estimate_bpm(audio: np.ndarray, sr: int) -> float:
    """Estimate tempo in BPM via onset energy autocorrelation."""
    hop = max(1, int(sr * 0.02))  # 50 Hz envelope
    n_frames = len(audio) // hop
    if n_frames < 50:
        return 90.0
    frames = audio[: n_frames * hop].reshape(n_frames, hop)
    energy = np.sqrt(np.mean(frames * frames, axis=1))
    onset = np.maximum(0.0, np.diff(energy, prepend=energy[0]))
    onset -= np.mean(onset)
    if np.std(onset) < 1e-6:
        return 90.0

    corr = np.correlate(onset, onset, mode="full")[len(onset) - 1 :]
    env_sr = sr / float(hop)
    min_lag = max(1, int(env_sr * 60.0 / 165.0))
    max_lag = min(len(corr) - 1, int(env_sr * 60.0 / 60.0))
    if max_lag <= min_lag:
        return 90.0
    best_lag = min_lag + int(np.argmax(corr[min_lag : max_lag + 1]))
    bpm = 60.0 * env_sr / float(best_lag)
    return round(float(np.clip(bpm, 60.0, 165.0)), 1)


def _estimate_key_and_hz(audio: np.ndarray, sr: int) -> Tuple[str, float]:
    """Estimate dominant fundamental frequency and musical key."""
    if len(audio) < 2048:
        return "C minor", 130.81
    sample = audio[: min(len(audio), sr * 10)]
    window = np.hanning(len(sample))
    spectrum = np.abs(np.fft.rfft(sample * window))
    freqs = np.fft.rfftfreq(len(sample), d=1.0 / sr)

    mask = (freqs >= 55.0) & (freqs <= 440.0)
    if not np.any(mask):
        return "C minor", 130.81
    peak_idx = int(np.argmax(spectrum[mask]))
    fund_hz = float(freqs[mask][peak_idx])

    midi = int(round(69 + 12 * math.log2(max(20.0, fund_hz) / 440.0)))
    note = NOTE_NAMES[midi % 12]
    return f"{note} minor", round(fund_hz, 2)


def seed_default_obsidian_stems(music_dir: Path) -> None:
    """Create procedural obsidian-aesthetic ambient stems if assets/music/ is empty."""
    sr = 44100
    dur = 16.0
    t = np.linspace(0.0, dur, int(sr * dur), endpoint=False, dtype=np.float32)

    specs = [
        ("dark_ambient", "obsidian_void_drone.wav", 65.41, 0.25, 0.12),   # C2 drone
        ("analytical", "obsidian_lattice_pulse.wav", 73.42, 2.0, 0.14),   # D2 rhythmic pulse
        ("tense", "obsidian_tension_riser.wav", 82.41, 3.5, 0.16),        # E2 tense pulse
    ]

    for mood, fname, f0, pulse_hz, amp in specs:
        folder = music_dir / mood
        folder.mkdir(parents=True, exist_ok=True)
        out_path = folder / fname
        if out_path.exists():
            continue

        # Sub-bass + fifth + minor-third harmonic pad
        pad = (
            0.55 * np.sin(2.0 * math.pi * f0 * t)
            + 0.25 * np.sin(2.0 * math.pi * (f0 * 1.498) * t)
            + 0.12 * np.sin(2.0 * math.pi * (f0 * 2.378) * t)
            + 0.08 * np.sin(2.0 * math.pi * (f0 * 4.0) * t)
        )
        # Slow breathing + rhythmic pulse
        lfo = 0.65 + 0.35 * np.sin(2.0 * math.pi * pulse_hz * t)
        slow_swell = 0.75 + 0.25 * np.sin(2.0 * math.pi * 0.125 * t)
        stereo_l = (pad * lfo * slow_swell * amp).astype(np.float32)
        stereo_r = (np.roll(pad, 120) * lfo * slow_swell * amp).astype(np.float32)
        stereo = np.stack([stereo_l, stereo_r], axis=1)
        sf.write(str(out_path), stereo, sr, subtype="PCM_16")


def index_music_library(
    music_dir: Path = Path("assets/music"),
    catalog_path: Path = Path("assets/music/music_catalog.json"),
    seed_if_empty: bool = True,
) -> MusicCatalog:
    """Scan `music_dir` and build `music_catalog.json`."""
    music_dir.mkdir(parents=True, exist_ok=True)
    files = [
        p
        for p in sorted(music_dir.rglob("*"))
        if p.is_file() and p.suffix.lower() in AUDIO_EXTENSIONS
    ]
    if not files and seed_if_empty:
        seed_default_obsidian_stems(music_dir)
        files = [
            p
            for p in sorted(music_dir.rglob("*"))
            if p.is_file() and p.suffix.lower() in AUDIO_EXTENSIONS
        ]

    tracks: List[MusicTrack] = []
    for idx, path in enumerate(files):
        rel = path.relative_to(music_dir)
        mood = rel.parts[0] if len(rel.parts) > 1 else "dark_ambient"
        audio, sr = _load_audio_mono(path)
        duration = round(len(audio) / float(sr), 3)
        rms = float(np.sqrt(np.mean(audio * audio))) if len(audio) > 0 else 1e-5
        rms_db = round(20.0 * math.log10(max(1e-6, rms)), 2)
        bpm = _estimate_bpm(audio, sr)
        key, fund_hz = _estimate_key_and_hz(audio, sr)

        tracks.append(
            MusicTrack(
                track_id=f"trk_{idx:03d}_{path.stem}",
                filename=path.name,
                path=str(path.as_posix()),
                mood=mood,
                bpm=bpm,
                key=key,
                fundamental_hz=fund_hz,
                rms_db=rms_db,
                duration_seconds=max(0.5, duration),
            )
        )

    catalog = MusicCatalog(tracks=tracks)
    catalog_path.parent.mkdir(parents=True, exist_ok=True)
    catalog_path.write_text(catalog.model_dump_json(indent=2), encoding="utf-8")
    return catalog
