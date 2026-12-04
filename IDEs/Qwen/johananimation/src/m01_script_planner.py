"""m01_script_planner: Converts raw script + niche into timed beats, moods, pitch curves & character prompts."""

from __future__ import annotations

import re
from typing import List, Sequence, Tuple

from src.models import Beat, CharacterBible, CinematographySpec, WordTimestamp

MOOD_KEYWORDS: dict[str, tuple[str, ...]] = {
    "tense": (
        "danger", "secret", "threat", "warning", "collapse", "trap", "never",
        "broken", "critical", "attack", "breach", "fear", "shadow", "dark",
        "clock", "zero", "dead", "war", "hidden", "expose", "risk",
    ),
    "analytical": (
        "system", "protocol", "algorithm", "data", "measure", "number", "proof",
        "structure", "pattern", "signal", "logic", "model", "layer", "entropy",
        "equation", "vector", "matrix", "frequency", "index", "method",
    ),
    "dark_ambient": (
        "silence", "void", "obsidian", "quiet", "night", "memory", "mind",
        "alone", "echo", "depth", "still", "time", "wait", "ancient", "truth",
    ),
}

MOOD_TO_EXPRESSION: dict[str, str] = {
    "dark_ambient": "neutral",
    "analytical": "analytical",
    "tense": "intense",
    "climax": "smirk",
    "ominous": "ominous",
}


def split_sentences(script_text: str) -> List[str]:
    """Split raw script into clean, non-empty rhetorical sentences."""
    normalized = re.sub(r"\s+", " ", script_text.strip())
    if not normalized:
        return []
    parts = re.split(r"(?<=[.!?])\s+", normalized)
    return [p.strip() for p in parts if p.strip()]


def classify_mood_and_intensity(sentence: str, index: int, total: int) -> Tuple[str, float, float]:
    """Return (mood, intensity, pitch_shift_semitones) for a beat."""
    lower = sentence.lower()
    scores = {
        mood: sum(1 for kw in kws if kw in lower)
        for mood, kws in MOOD_KEYWORDS.items()
    }

    progress = index / max(1, total - 1) if total > 1 else 0.5
    best_mood = max(scores, key=lambda m: scores[m])
    if scores[best_mood] == 0:
        best_mood = "analytical" if index % 2 == 1 else "dark_ambient"

    # Base intensity rises along the narrative arc and peaks near the climax.
    base_intensity = 0.38 + 0.42 * progress
    if best_mood == "tense":
        base_intensity = min(1.0, base_intensity + 0.18)
    elif best_mood == "dark_ambient":
        base_intensity = max(0.25, base_intensity - 0.08)

    # Concurrent pitch modulation curve: subtle semitone shift (+0.0 to +1.8 st for climax, -0.8 st for ominous drops)
    if index == total - 1 and total >= 3:
        pitch_st = -0.75 if best_mood == "dark_ambient" else 1.5
    elif best_mood == "tense":
        pitch_st = round(0.5 + 1.25 * progress, 2)
    elif best_mood == "analytical":
        pitch_st = round(0.25 * progress, 2)
    else:
        pitch_st = round(-0.5 * (1.0 - progress), 2)

    return best_mood, round(base_intensity, 3), pitch_st


def build_character_prompt(bible: CharacterBible, expression: str) -> str:
    """Merge immutable character bible identity with beat-specific expression preset."""
    expr_desc = bible.expression_presets.get(
        expression,
        bible.expression_presets.get("neutral", "composed stoic expression"),
    )
    return f"{bible.identity_prompt}, {expr_desc}"


def plan_script_beats(
    script_text: str,
    bible: CharacterBible,
    words_per_second: float = 2.6,
) -> List[Beat]:
    """Create initial timed beats from raw script text prior to forced alignment."""
    sentences = split_sentences(script_text)
    if not sentences:
        raise ValueError("Script text is empty; cannot plan beats.")

    beats: List[Beat] = []
    cursor = 0.0
    total = len(sentences)

    for idx, sentence in enumerate(sentences):
        word_count = max(1, len(sentence.split()))
        est_duration = max(1.4, round(word_count / words_per_second + 0.25, 3))
        mood, intensity, pitch_st = classify_mood_and_intensity(sentence, idx, total)
        expression = MOOD_TO_EXPRESSION.get(mood, "neutral")
        if idx == total - 1 and total >= 3 and intensity >= 0.7:
            expression = "smirk"

        # RDCAS 3.0 Law 2 & Law 4: Intentional cinematography & varied camera distance/movement
        if idx == 0:
            cine = CinematographySpec(
                composition="centered_symmetry",
                perspective="eye_level",
                movement="push_in",
                camera_distance="medium",
                narrative_justification="Open with calm authority and draw viewer inward",
            )
        elif idx == total - 1 and total >= 3:
            cine = CinematographySpec(
                composition="rule_of_thirds",
                perspective="low_angle",
                movement="hold",
                camera_distance="close_up",
                narrative_justification="Stillness and close framing amplify final psychological blow",
            )
        elif mood == "tense":
            cine = CinematographySpec(
                composition="rule_of_thirds",
                perspective="low_angle",
                movement="push_in",
                camera_distance="close_up",
                narrative_justification="Tighten framing as tension escalates",
            )
        else:
            cine = CinematographySpec(
                composition="negative_space_left" if idx % 2 == 1 else "rule_of_thirds",
                perspective="eye_level",
                movement="pan_right" if idx % 2 == 1 else "pull_back",
                camera_distance="medium",
                narrative_justification="Vary visual rhythm and camera distance across analytical beats",
            )

        beat = Beat(
            beat_id=f"beat_{idx:03d}",
            index=idx,
            text=sentence,
            start_time=round(cursor, 3),
            end_time=round(cursor + est_duration, 3),
            mood=mood,
            intensity=intensity,
            pitch_shift_semitones=pitch_st,
            expression=expression,
            character_prompt=build_character_prompt(bible, expression),
            cinematography=cine,
        )
        beats.append(beat)
        cursor += est_duration

    return beats


def refine_beats_with_words(
    beats: List[Beat],
    words: Sequence[WordTimestamp],
    total_duration: float,
) -> List[Beat]:
    """Snap beat start/end boundaries to exact forced-aligned word timestamps."""
    if not beats or not words:
        return beats

    word_idx = 0
    num_words = len(words)
    refined: List[Beat] = []

    for idx, beat in enumerate(beats):
        beat_word_count = max(1, len(re.findall(r"\S+", beat.text)))
        start_idx = min(word_idx, num_words - 1)
        end_idx = min(num_words - 1, start_idx + beat_word_count - 1)

        start_t = 0.0 if idx == 0 else words[start_idx].start
        if idx == len(beats) - 1:
            end_t = max(total_duration, words[-1].end)
        else:
            next_start = words[min(num_words - 1, end_idx + 1)].start
            end_t = max(words[end_idx].end, (words[end_idx].end + next_start) / 2.0)

        updated = beat.model_copy(
            update={
                "start_time": round(start_t, 3),
                "end_time": round(max(start_t + 0.2, end_t), 3),
            }
        )
        refined.append(updated)
        word_idx = min(num_words, end_idx + 1)

    return refined
