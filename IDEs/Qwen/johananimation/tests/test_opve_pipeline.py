"""Automated verification suite for the Obsidian Procedural Video Engine (OPVE)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

from src.m01_script_planner import plan_script_beats, refine_beats_with_words
from src.m02_voiceover_aistudio import synthesize_voiceover_mock
from src.m03_align_captions import align_script_and_audio
from src.m04_character_gen import chromakey_to_rgba, render_procedural_character
from src.m05_music_indexer import index_music_library
from src.m05_music_scorer import score_and_mix_audio
from src.m06_compositor_shell import assemble_compositor_bundle
from src.m07_frame_renderer import render_project_to_mp4
from src.models import ChannelProfile, CharacterBible, ProjectManifest


def test_script_planner_and_word_refinement(tmp_path: Path) -> None:
    bible = CharacterBible(identity_prompt="Test strategist")
    script = (
        "Every cryptographic system begins with silence. "
        "When the key leaks, the threat escalates fast. "
        "Verify the proof before collapse."
    )
    beats = plan_script_beats(script, bible)
    assert len(beats) == 3
    assert beats[0].start_time == 0.0
    assert all(b.end_time > b.start_time for b in beats)
    assert all("Test strategist" in b.character_prompt for b in beats)

    vo_wav = tmp_path / "vo.wav"
    synthesize_voiceover_mock(script, vo_wav)
    assert vo_wav.exists() and vo_wav.stat().st_size > 4000

    words_path = tmp_path / "words.json"
    amp_path = tmp_path / "amp.json"
    words, env = align_script_and_audio(vo_wav, script, words_path, amp_path, fps=30, use_whisper=False)
    assert len(words) == len(script.split())
    assert len(env.values) > 10
    assert all(0.0 <= v <= 1.0 for v in env.values)

    refined = refine_beats_with_words(beats, words, env.duration_seconds)
    assert refined[0].start_time == 0.0
    assert refined[-1].end_time >= words[-1].end


def test_chromakey_matting_and_procedural_char() -> None:
    # Solid green background with a dark gray square in center
    img = Image.new("RGB", (128, 128), (0, 255, 0))
    for x in range(40, 88):
        for y in range(40, 88):
            img.putpixel((x, y), (30, 32, 40))
    cutout = chromakey_to_rgba(img, tolerance=0.22)
    arr = np.array(cutout)
    assert arr[5, 5, 3] == 0       # Green corner is transparent
    assert arr[64, 64, 3] == 255   # Center subject is opaque

    proc = render_procedural_character("intense", 256, 384)
    assert proc.mode == "RGBA"
    assert proc.size == (256, 384)


def test_end_to_end_mock_build_and_render(tmp_path: Path) -> None:
    music_dir = tmp_path / "music"
    catalog_path = music_dir / "music_catalog.json"
    catalog = index_music_library(music_dir=music_dir, catalog_path=catalog_path, seed_if_empty=True)
    assert len(catalog.tracks) == 3

    proj_dir = tmp_path / "proj"
    proj_dir.mkdir(parents=True, exist_ok=True)
    script = "Obsidian systems endure. Precision beats noise."
    bible = CharacterBible(identity_prompt="Minimalist strategist", backend_preference="procedural")
    channel = ChannelProfile(width=540, height=960, fps=15)

    beats = plan_script_beats(script, bible)
    vo_wav = proj_dir / "vo.wav"
    synthesize_voiceover_mock(script, vo_wav)

    words_path = proj_dir / "words.json"
    amp_path = proj_dir / "amp.json"
    words, env = align_script_and_audio(vo_wav, script, words_path, amp_path, fps=channel.fps, use_whisper=False)
    beats = refine_beats_with_words(beats, words, env.duration_seconds)

    char_dir = proj_dir / "characters"
    char_dir.mkdir(parents=True, exist_ok=True)
    for idx, b in enumerate(beats):
        cpath = char_dir / f"c_{b.expression}.png"
        if not cpath.exists():
            render_procedural_character(b.expression, 384, 512).save(cpath)
        beats[idx] = b.model_copy(update={"character_image_path": str(cpath)})

    mixed_wav = proj_dir / "mixed.wav"
    segments = score_and_mix_audio(vo_wav, beats, catalog_path, env.duration_seconds, proj_dir / "work", mixed_wav)
    assert mixed_wav.exists() and len(segments) >= 1

    manifest = ProjectManifest(
        project_slug="test_proj",
        niche="cryptography",
        script_text=script,
        duration_seconds=env.duration_seconds,
        width=channel.width,
        height=channel.height,
        fps=channel.fps,
        voiceover_wav_path=str(vo_wav),
        mixed_audio_wav_path=str(mixed_wav),
        words_json_path=str(words_path),
        amplitude_json_path=str(amp_path),
        beats=beats,
        music_segments=segments,
    )
    bundle_idx = assemble_compositor_bundle(manifest, channel, words, env, proj_dir)
    manifest = manifest.model_copy(update={"bundle_html_path": str(bundle_idx)})

    out_mp4 = proj_dir / "final.mp4"
    render_project_to_mp4(manifest, output_mp4=out_mp4, max_seconds=1.5)
    assert out_mp4.exists() and out_mp4.stat().st_size > 10_000

    # Verify video + audio streams via ffprobe
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(out_mp4)],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    streams = json.loads(probe.stdout.decode("utf-8"))["streams"]
    codec_types = {s["codec_type"] for s in streams}
    assert codec_types == {"video", "audio"}
