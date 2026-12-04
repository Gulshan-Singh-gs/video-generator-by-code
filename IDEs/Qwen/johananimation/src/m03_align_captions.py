"""m03_align_captions: CPU faster-whisper alignment -> words.json + RMS amplitude.json."""

from __future__ import annotations

import json
import re
from difflib import SequenceMatcher
from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np
import soundfile as sf

from src.models import AmplitudeEnvelope, WordTimestamp


def extract_rms_envelope(
    wav_path: Path,
    fps: int = 30,
    attack: float = 0.45,
    release: float = 0.20,
) -> AmplitudeEnvelope:
    """Compute normalized [0, 1] RMS amplitude envelope sampled at `fps` Hz."""
    audio, sr = sf.read(str(wav_path), dtype="float32")
    if audio.ndim > 1:
        audio = np.mean(audio, axis=1)

    duration = len(audio) / float(sr)
    hop_seconds = 1.0 / float(fps)
    hop_samples = max(1, int(round(sr * hop_seconds)))
    win_samples = max(hop_samples, int(round(sr * 0.05)))

    raw_rms: list[float] = []
    for start in range(0, len(audio), hop_samples):
        window = audio[start : start + win_samples]
        if len(window) == 0:
            raw_rms.append(0.0)
        else:
            raw_rms.append(float(np.sqrt(np.mean(window * window))))

    if not raw_rms:
        return AmplitudeEnvelope(hop_seconds=hop_seconds, duration_seconds=0.0, values=[])

    arr = np.array(raw_rms, dtype=np.float32)
    peak = float(np.percentile(arr, 98)) if len(arr) > 5 else float(np.max(arr))
    if peak > 1e-6:
        arr = np.clip(arr / peak, 0.0, 1.0)
    else:
        arr = np.zeros_like(arr)

    # Smooth attack/release for organic visual reactivity
    smoothed = np.zeros_like(arr)
    prev = 0.0
    for i, val in enumerate(arr):
        coeff = attack if val > prev else release
        prev = prev + coeff * (float(val) - prev)
        smoothed[i] = round(prev, 4)

    return AmplitudeEnvelope(
        hop_seconds=round(hop_seconds, 6),
        duration_seconds=round(duration, 4),
        values=[float(v) for v in smoothed],
    )


def _align_tokens_to_script(
    script_words: List[str],
    asr_words: List[Tuple[str, float, float, float]],
    total_duration: float,
) -> List[WordTimestamp]:
    """Align ASR word timestamps back to exact ground-truth script tokens."""
    if not script_words:
        return []
    if not asr_words:
        return align_proportional(script_words, total_duration)

    norm_script = [re.sub(r"[^\w']", "", w.lower()) for w in script_words]
    norm_asr = [re.sub(r"[^\w']", "", w[0].lower()) for w in asr_words]

    matcher = SequenceMatcher(None, norm_script, norm_asr, autojunk=False)
    mapped: List[Optional[Tuple[float, float, float]]] = [None] * len(script_words)

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for offset in range(i2 - i1):
                _, s, e, conf = asr_words[j1 + offset]
                mapped[i1 + offset] = (s, e, conf)
        elif tag == "replace" and (i2 - i1) == (j2 - j1):
            for offset in range(i2 - i1):
                _, s, e, conf = asr_words[j1 + offset]
                mapped[i1 + offset] = (s, e, conf * 0.85)

    # Interpolate any unmapped script tokens between nearest anchored neighbors
    result: List[WordTimestamp] = []
    n = len(script_words)
    idx = 0
    while idx < n:
        if mapped[idx] is not None:
            s, e, c = mapped[idx]  # type: ignore[misc]
            result.append(WordTimestamp(word=script_words[idx], start=round(s, 3), end=round(max(s + 0.05, e), 3), confidence=round(c, 3)))
            idx += 1
        else:
            run_start = idx
            while idx < n and mapped[idx] is None:
                idx += 1
            run_end = idx
            t_start = result[-1].end if result else 0.0
            t_end = mapped[run_end][0] if (run_end < n and mapped[run_end] is not None) else total_duration
            t_end = max(t_start + 0.08 * (run_end - run_start), t_end)
            step = (t_end - t_start) / (run_end - run_start)
            for k in range(run_end - run_start):
                ws = t_start + k * step
                we = t_start + (k + 1) * step
                result.append(
                    WordTimestamp(
                        word=script_words[run_start + k],
                        start=round(ws, 3),
                        end=round(max(ws + 0.05, we), 3),
                        confidence=0.6,
                    )
                )
    return result


def align_proportional(script_words: List[str], total_duration: float) -> List[WordTimestamp]:
    """Deterministic character-weighted fallback alignment when ASR is unavailable."""
    if not script_words:
        return []
    lead = min(0.15, total_duration * 0.05)
    tail = min(0.2, total_duration * 0.05)
    usable = max(0.5, total_duration - lead - tail)
    weights = [max(2, len(re.sub(r"\W+", "", w))) + (3 if w.endswith((".", "!", "?")) else 0) for w in script_words]
    total_w = float(sum(weights))

    cursor = lead
    out: List[WordTimestamp] = []
    for word, w in zip(script_words, weights):
        dur = usable * (w / total_w)
        out.append(
            WordTimestamp(
                word=word,
                start=round(cursor, 3),
                end=round(cursor + max(0.05, dur * 0.92), 3),
                confidence=0.75,
            )
        )
        cursor += dur
    return out


def align_script_and_audio(
    wav_path: Path,
    script_text: str,
    words_json_path: Path,
    amplitude_json_path: Path,
    fps: int = 30,
    whisper_model_size: str = "tiny.en",
    use_whisper: bool = True,
) -> Tuple[List[WordTimestamp], AmplitudeEnvelope]:
    """Extract RMS amplitude envelope and forced-aligned word timestamps."""
    envelope = extract_rms_envelope(wav_path, fps=fps)
    script_words = [w for w in script_text.strip().split() if w]

    aligned_words: List[WordTimestamp] = []
    if use_whisper and script_words:
        try:
            from faster_whisper import WhisperModel

            model = WhisperModel(whisper_model_size, device="cpu", compute_type="int8")
            segments, _ = model.transcribe(
                str(wav_path),
                word_timestamps=True,
                initial_prompt=script_text[:200],
            )
            asr_words: List[Tuple[str, float, float, float]] = []
            for seg in segments:
                if seg.words:
                    for w in seg.words:
                        asr_words.append((w.word.strip(), float(w.start), float(w.end), float(w.probability)))
            if asr_words:
                aligned_words = _align_tokens_to_script(script_words, asr_words, envelope.duration_seconds)
        except Exception:
            aligned_words = []

    if not aligned_words:
        aligned_words = align_proportional(script_words, envelope.duration_seconds)

    words_json_path.parent.mkdir(parents=True, exist_ok=True)
    words_json_path.write_text(
        json.dumps([w.model_dump() for w in aligned_words], indent=2),
        encoding="utf-8",
    )
    amplitude_json_path.write_text(
        envelope.model_dump_json(indent=2),
        encoding="utf-8",
    )
    return aligned_words, envelope
