"""cli: Unified CLI orchestrator for the Obsidian Procedural Video Engine (OPVE)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.table import Table

from src.m01_script_planner import plan_script_beats, refine_beats_with_words
from src.m02_voiceover_aistudio import generate_voiceover, launch_login_session
from src.m03_align_captions import align_script_and_audio
from src.m04_character_gen import generate_characters_for_beats
from src.m05_music_indexer import index_music_library
from src.m05_music_scorer import score_and_mix_audio
from src.m06_compositor_shell import assemble_compositor_bundle
from src.m07_frame_renderer import render_project_to_mp4
from src.m08_artistic_critic import evaluate_project
from src.models import ChannelProfile, CharacterBible, ProjectManifest

console = Console()

DEFAULT_SAMPLE_SCRIPT = (
    "Every cryptographic system begins with a single silent assumption. "
    "When that assumption breaks, the entire architecture collapses from within. "
    "Observe the signal carefully, because truth hides inside the smallest anomaly."
)


def _load_channel_profile(path: Path = Path("config/channel_profile.json")) -> ChannelProfile:
    if path.exists():
        return ChannelProfile.model_validate(json.loads(path.read_text(encoding="utf-8")))
    return ChannelProfile()


def _load_character_bible(path: Path = Path("config/character_bible.json")) -> CharacterBible:
    if path.exists():
        return CharacterBible.model_validate(json.loads(path.read_text(encoding="utf-8")))
    return CharacterBible(identity_prompt="Minimalist anime-noir strategist, high-collar black coat")


@click.group()
def cli() -> None:
    """Obsidian Procedural Video Engine (OPVE) CLI."""


@cli.command()
@click.option("--project", required=True, help="Project slug under projects/.")
@click.option("--niche", default="cryptography", help="Visual niche for procedural background.")
def init(project: str, niche: str) -> None:
    """Initialize an isolated project workspace."""
    proj_dir = Path("projects") / project
    proj_dir.mkdir(parents=True, exist_ok=True)
    script_file = proj_dir / "script.txt"
    if not script_file.exists():
        script_file.write_text(DEFAULT_SAMPLE_SCRIPT, encoding="utf-8")

    channel = _load_channel_profile()
    manifest = ProjectManifest(
        project_slug=project,
        niche=niche,
        script_text=script_file.read_text(encoding="utf-8"),
        width=channel.width,
        height=channel.height,
        fps=channel.fps,
    )
    (proj_dir / "manifest.json").write_text(manifest.model_dump_json(indent=2), encoding="utf-8")
    console.print(f"[green]Initialized project[/green] [bold]{project}[/bold] at {proj_dir}")


@cli.command("index-music")
@click.option("--music-dir", default="assets/music", type=click.Path(path_type=Path))
def index_music(music_dir: Path) -> None:
    """Scan assets/music/ and generate music_catalog.json."""
    catalog_path = music_dir / "music_catalog.json"
    catalog = index_music_library(music_dir=music_dir, catalog_path=catalog_path, seed_if_empty=True)

    table = Table(title="OPVE Music Catalog")
    table.add_column("Track ID", style="cyan")
    table.add_column("Mood", style="magenta")
    table.add_column("BPM", justify="right")
    table.add_column("Key")
    table.add_column("RMS (dB)", justify="right")
    table.add_column("Dur (s)", justify="right")
    for t in catalog.tracks:
        table.add_row(t.track_id, t.mood, str(t.bpm), t.key, str(t.rms_db), str(t.duration_seconds))
    console.print(table)


@cli.command()
def login() -> None:
    """Launch persistent Chromium session for one-time Google AI Studio login."""
    launch_login_session()


@cli.command()
@click.option("--project", required=True, help="Project slug under projects/.")
@click.option("--niche", default="psychology", help="Script domain/niche for Layer 0.")
@click.option("--script-file", type=click.Path(exists=True, path_type=Path), default=None)
@click.option("--mock", is_flag=True, help="Use offline deterministic voiceover & procedural character.")
@click.option("--no-whisper", is_flag=True, help="Skip faster-whisper and use proportional alignment.")
@click.option("--no-music", is_flag=True, help="Skip Track B background music and use voiceover audio only.")
@click.option("--tts-model", default="2.5 Pro Preview", help="Google AI Studio TTS model name.")
@click.option("--voice", default="Charon", help="Google AI Studio TTS voice name.")
@click.option("--headed", is_flag=True, help="Run Google AI Studio browser automation in headed (visible) mode.")
def build(
    project: str,
    niche: str,
    script_file: Optional[Path],
    mock: bool,
    no_whisper: bool,
    no_music: bool,
    tts_model: str,
    voice: str,
    headed: bool,
) -> None:
    """Compile script into timed beats, voiceover, alignment, characters, music mix & compositor bundle."""
    proj_dir = Path("projects") / project
    proj_dir.mkdir(parents=True, exist_ok=True)

    if script_file is not None:
        script_text = script_file.read_text(encoding="utf-8").strip()
        (proj_dir / "script.txt").write_text(script_text, encoding="utf-8")
    elif (proj_dir / "script.txt").exists():
        script_text = (proj_dir / "script.txt").read_text(encoding="utf-8").strip()
    else:
        script_text = DEFAULT_SAMPLE_SCRIPT
        (proj_dir / "script.txt").write_text(script_text, encoding="utf-8")

    channel = _load_channel_profile()
    bible = _load_character_bible()

    # Ensure music catalog exists
    catalog_path = Path("assets/music/music_catalog.json")
    if not catalog_path.exists():
        console.print("[yellow]Music catalog missing; indexing assets/music/...[/yellow]")
        index_music_library(Path("assets/music"), catalog_path, seed_if_empty=True)

    console.print("[cyan]1/6 Planning script beats & mood/pitch curves...[/cyan]")
    beats = plan_script_beats(script_text, bible)

    console.print(f"[cyan]2/6 Synthesizing Track A voiceover (model={tts_model}, voice={voice})...[/cyan]")
    vo_wav = proj_dir / "voiceover.wav"
    generate_voiceover(
        script_text,
        vo_wav,
        mock=mock,
        tts_model=tts_model,
        voice_name=voice,
        headless=not headed,
    )

    console.print("[cyan]3/6 Aligning captions (words.json) & extracting RMS amplitude...[/cyan]")
    words_path = proj_dir / "words.json"
    amp_path = proj_dir / "amplitude.json"
    words, envelope = align_script_and_audio(
        vo_wav,
        script_text,
        words_path,
        amp_path,
        fps=channel.fps,
        use_whisper=not no_whisper,
    )
    beats = refine_beats_with_words(beats, words, envelope.duration_seconds)

    console.print("[cyan]4/6 Generating Layer 1 character cutouts...[/cyan]")
    beats = generate_characters_for_beats(beats, bible, proj_dir / "characters", mock=mock)

    mixed_wav = proj_dir / "mixed_audio.wav"
    if no_music:
        console.print("[yellow]5/6 Skipping Track B music (--no-music); using voiceover audio only...[/yellow]")
        import subprocess

        subprocess.run(
            ["ffmpeg", "-y", "-i", str(vo_wav), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(mixed_wav)],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        music_segments = []
    else:
        console.print("[cyan]5/6 Scoring Track B music (pitch shift + crossfade + sidechain ducking)...[/cyan]")
        music_segments = score_and_mix_audio(
            voiceover_wav=vo_wav,
            beats=beats,
            catalog_path=catalog_path,
            total_duration=envelope.duration_seconds,
            work_dir=proj_dir / "audio_work",
            mixed_out_wav=mixed_wav,
        )

    manifest = ProjectManifest(
        project_slug=project,
        niche=niche,
        script_text=script_text,
        duration_seconds=envelope.duration_seconds,
        width=channel.width,
        height=channel.height,
        fps=channel.fps,
        voiceover_wav_path=str(vo_wav),
        mixed_audio_wav_path=str(mixed_wav),
        words_json_path=str(words_path),
        amplitude_json_path=str(amp_path),
        theme_html_path=str(proj_dir / "theme.html"),
        final_mp4_path=str(proj_dir / "final.mp4"),
        beats=beats,
        music_segments=music_segments,
    )

    console.print("[cyan]6/6 Assembling 4-layer compositor bundle...[/cyan]")
    bundle_index = assemble_compositor_bundle(manifest, channel, words, envelope, proj_dir)
    manifest = manifest.model_copy(update={"bundle_html_path": str(bundle_index)})
    (proj_dir / "manifest.json").write_text(manifest.model_dump_json(indent=2), encoding="utf-8")

    console.print(f"[green]Build complete![/green] Manifest saved to {proj_dir / 'manifest.json'}")


@cli.command()
@click.option("--project", required=True, help="Project slug under projects/.")
@click.option("--output", type=click.Path(path_type=Path), default=None)
@click.option("--max-seconds", type=float, default=None, help="Optional cap for fast preview renders.")
def render(project: str, output: Optional[Path], max_seconds: Optional[float]) -> None:
    """Render project deterministically via Playwright seek(t) -> FFmpeg -> MP4."""
    proj_dir = Path("projects") / project
    manifest_path = proj_dir / "manifest.json"
    if not manifest_path.exists():
        raise click.ClickException(f"Manifest not found at {manifest_path}. Run `build` first.")

    manifest = ProjectManifest.model_validate(json.loads(manifest_path.read_text(encoding="utf-8")))
    console.print(
        f"[cyan]Rendering {manifest.width}x{manifest.height} @ {manifest.fps}fps "
        f"({manifest.duration_seconds:.2f}s)...[/cyan]"
    )
    out_mp4 = render_project_to_mp4(manifest, output_mp4=output, max_seconds=max_seconds)
    console.print(f"[green]Rendered MP4:[/green] {out_mp4}")


@cli.command()
@click.option("--project", required=True, help="Project slug under projects/.")
def critique(project: str) -> None:
    """Run RDCAS 3.0 Independent Artistic Critic on rendered project."""
    proj_dir = Path("projects") / project
    manifest_path = proj_dir / "manifest.json"
    if not manifest_path.exists():
        raise click.ClickException(f"Manifest not found at {manifest_path}.")

    manifest = ProjectManifest.model_validate(json.loads(manifest_path.read_text(encoding="utf-8")))
    scorecard = evaluate_project(manifest, proj_dir)

    table = Table(title=f"RDCAS 3.0 Artistic Critic — {project}")
    table.add_column("Dimension", style="cyan")
    table.add_column("Score", justify="right", style="magenta")
    table.add_row("Narrative coherence", str(scorecard.narrative_coherence))
    table.add_row("Visual composition", str(scorecard.visual_composition))
    table.add_row("Character consistency", str(scorecard.character_consistency))
    table.add_row("Animation quality", str(scorecard.animation_quality))
    table.add_row("Typography & branding", str(scorecard.typography_and_branding))
    table.add_row("Sound design", str(scorecard.sound_design))
    table.add_row("Audio-visual sync", str(scorecard.audio_visual_sync))
    table.add_row("Overall cohesion", str(scorecard.overall_cohesion))
    table.add_row("[bold]AVERAGE[/bold]", f"[bold]{scorecard.average_score} / 10[/bold]")
    table.add_row("[bold]STATE[/bold]", f"[bold]{scorecard.quality_state}[/bold]")
    console.print(table)

    if scorecard.actionable_revisions:
        console.print("[yellow]Actionable Revisions:[/yellow]")
        for rev in scorecard.actionable_revisions:
            console.print(f"  - {rev}")
    else:
        console.print("[green]Passed RDCAS 3.0 release threshold (>= 8.5 / 10). Ready for human review.[/green]")


if __name__ == "__main__":
    cli()
