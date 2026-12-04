"""Rebuild ep01_master compositor bundle using the Perchance oil-painting scene plates."""
import json
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.models import AmplitudeEnvelope, ChannelProfile, WordTimestamp, ProjectManifest
from src.m06_compositor_shell import assemble_compositor_bundle

ROOT = Path(__file__).resolve().parent
PROJ = ROOT / "projects" / "ep01_master"
ASSETS = ROOT / "assets" / "ep01"

SCENES = [
    "scene1_king_throne.png",
    "scene2_courtier_brilliance.png",
    "scene3_king_insecurity.png",
    "scene4_courtier_defers.png",
    "scene5_king_spotlight.png",
    "scene6_courtier_shadow_guidance.png",
    "scene7_downfall.png",
]

manifest = ProjectManifest.model_validate(json.loads((PROJ / "manifest.json").read_text(encoding="utf-8")))

# Map each beat to its scene plate
assert len(manifest.beats) == len(SCENES), (len(manifest.beats), len(SCENES))
beats = []
for beat, scene in zip(manifest.beats, SCENES):
    path = str((ASSETS / scene).resolve())
    beats.append(beat.model_copy(update={"character_image_path": path}))

manifest = manifest.model_copy(update={"beats": beats, "quality_state": "render_completed"})

channel = ChannelProfile.model_validate(json.loads((ROOT / "config/channel_profile.json").read_text(encoding="utf-8")))
words = [WordTimestamp.model_validate(w) for w in json.loads((PROJ / "words.json").read_text(encoding="utf-8"))]
amplitude = AmplitudeEnvelope.model_validate(json.loads((PROJ / "amplitude.json").read_text(encoding="utf-8")))

bundle_index = assemble_compositor_bundle(
    manifest, channel, words, amplitude, PROJ, templates_dir=PROJ / "_scene_templates"
)
manifest = manifest.model_copy(update={"bundle_html_path": str(bundle_index)})
(PROJ / "manifest.json").write_text(manifest.model_dump_json(indent=2), encoding="utf-8")
print("bundle:", bundle_index)
print("manifest updated, beats site:", len(manifest.beats))
