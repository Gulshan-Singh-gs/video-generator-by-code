"""Full per-episode runner for the 48 Laws batch.

Given a production-prompt script (E3-E7 or laws/08-48) and a set of already-
generated real scene plates, this orchestrates the pipeline:
  1. write the project script.txt from the narration lines
  2. `src.cli build` (no --mock) -> Google AI Studio voiceover + words + music + bundle
  3. remap beats to the 7 real scene plates (by narration sentence order)
  4. re-assemble the bundle with the real plates
  5. render final.mp4
  6. run RDCAS critique
  7. deliver mp4 to Social Media + write YouTube metadata

The mapping assigns beats to scenes cumulatively by counting the sentences in
each scene's narration (beats are created per sentence by the planner), which
is robust to multi-sentence narrations.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from episode_parser import parse_episode_script

ROOT = Path(r"C:\Users\Code66\IDEs\Qwen\johananimation")
SOCIAL = Path(r"C:\Users\Code66\Documents\Social Media")
PY = ROOT / ".venv" / "Scripts" / "python.exe"
ASSETS_REAL = ROOT / "assets" / "ep02_real"  # template; will use per-episode dir


def count_sentences(text: str) -> int:
    if not text.strip():
        return 1
    return len([s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()])


def build_scene_to_beat_mapping(scenes, num_beats: int):
    """Distribute beat indices to scenes by cumulative sentence counts."""
    # total sentence budget
    sentence_counts = [count_sentences(s.narration) for s in scenes]
    total = sum(sentence_counts)
    mapping = {}
    idx = 0
    for si, sc in enumerate(scenes):
        n = sentence_counts[si]
        start = idx
        # give scene ~ proportion of beats
        span = max(1, round(num_beats * n / total))
        end = min(num_beats, start + span) if si < len(scenes) - 1 else num_beats
        for b in range(start, end):
            mapping[b] = si + 1  # 1-based scene number
        idx = end
    # fill any gaps (if last scene didn't get all remaining)
    for b in range(idx, num_beats):
        mapping[b] = len(scenes)
    return mapping


def run_episode(script_path: Path, plate_dir: Path, slug: str, niche: str = "psychology"):
    ep = parse_episode_script(script_path)
    proj = ROOT / "projects" / slug
    proj.mkdir(parents=True, exist_ok=True)

    # 1. script.txt = narration lines joined
    narration = " ".join(s.narration for s in ep.scenes if s.narration)
    (proj / "script.txt").write_text(narration, encoding="utf-8")
    print(f"[{slug}] script.txt = {len(narration)} chars, {len(ep.scenes)} scenes")

    # 2. build (non-mock -> Google AI Studio voiceover)
    cmd = [str(PY), "-m", "src.cli", "build", "--project", slug,
           "--niche", niche, "--tts-model", "2.5 Pro Preview", "--voice", "Charon", "--headed"]
    print(f"[{slug}] build: {' '.join(cmd)}")
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=900)
    print(r.stdout[-2000:])
    if r.returncode != 0:
        print(r.stderr[-3000:])
        raise RuntimeError(f"build failed for {slug}")

    # 3. load manifest, map beats to scene plates
    manifest_path = proj / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    beats = manifest["beats"]
    num_beats = len(beats)
    mapping = build_scene_to_beat_mapping(ep.scenes, num_beats)
    print(f"[{slug}] {num_beats} beats -> scene map: {mapping}")

    # plate files: expect scene1..7 .jpg in plate_dir
    for b in beats:
        scene_no = mapping.get(b["index"], min(7, b["index"] + 1))
        plate = plate_dir / f"scene{scene_no}" / "hero.jpg"
        if not plate.exists():
            # fallback to any jpg in that scene folder?
            raise FileNotFoundError(f"missing plate {plate}")
        b["character_image_path"] = str(plate.resolve())

    # quality state for bundle
    manifest["quality_state"] = "render_completed"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    # 4. re-assemble bundle + render
    return _assemble_and_render(proj, slug)


def _assemble_and_render(proj: Path, slug: str):
    import sys as _sys
    _sys.path.insert(0, str(ROOT))
    from src.models import AmplitudeEnvelope, ChannelProfile, ProjectManifest, WordTimestamp
    from src.m06_compositor_shell import assemble_compositor_bundle

    manifest = ProjectManifest.model_validate(json.loads((proj / "manifest.json").read_text(encoding="utf-8")))
    channel = ChannelProfile.model_validate(json.loads((ROOT / "config/channel_profile.json").read_text(encoding="utf-8")))
    words = [WordTimestamp.model_validate(w) for w in json.loads((proj / "words.json").read_text(encoding="utf-8"))]
    amplitude = AmplitudeEnvelope.model_validate(json.loads((proj / "amplitude.json").read_text(encoding="utf-8")))

    bundle = assemble_compositor_bundle(manifest, channel, words, amplitude, proj)
    manifest = manifest.model_copy(update={"bundle_html_path": str(bundle)})
    (proj / "manifest.json").write_text(manifest.model_dump_json(indent=2), encoding="utf-8")
    print(f"[{slug}] bundle: {bundle}")

    # render
    cmd = [str(PY), "-m", "src.cli", "render", "--project", slug]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=1800)
    print(r.stdout[-1500:])
    if r.returncode != 0:
        print(r.stderr[-3000:])
        raise RuntimeError(f"render failed for {slug}")

    # critique (RDCAS)
    from src.m08_artistic_critic import evaluate_project
    from src.models import ProjectManifest as PM
    score = evaluate_project(PM.model_validate(json.loads((proj / "manifest.json").read_text(encoding="utf-8"))), proj)
    print(f"[{slug}] RDCAS average = {score.average_score} (state={score.quality_state})")
    if score.average_score < 8.5:
        raise RuntimeError(f"critique below threshold for {slug}: {score.average_score}")
    return proj / "final.mp4"


if __name__ == "__main__":
    # usage: run_episode.py <script> <plate_dir> <slug>
    if len(sys.argv) < 4:
        print("usage: run_episode.py <script> <plate_dir> <slug>")
        sys.exit(2)
    run_episode(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
