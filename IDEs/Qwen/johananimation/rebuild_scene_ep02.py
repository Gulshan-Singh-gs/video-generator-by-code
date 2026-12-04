"""Rebuild ep02_master compositor bundle using the Perchance oil-painting scene plates."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.models import AmplitudeEnvelope, ChannelProfile, WordTimestamp, ProjectManifest
from src.m06_compositor_shell import assemble_compositor_bundle

ROOT = Path(__file__).resolve().parent
PROJ = ROOT / "projects" / "ep02_master"
ASSETS = ROOT / "assets" / "ep02_real"

# Beat index -> scene plate (10 beats, 7 scenes; some scenes span two beats)
SCENE_BY_BEAT = {
    0: "scene1_dining_hook.jpg",
    1: "scene2_library_familiarity.jpg",
    2: "scene2_library_familiarity.jpg",
    3: "scene3_envy_concealed.jpg",
    4: "scene4_law_reveal_manuscript.jpg",
    5: "scene5_strategic_chess.jpg",
    6: "scene6_application_handshake.jpg",
    7: "scene6_application_handshake.jpg",
    8: "scene7_final_punch_empty_chairs.jpg",
    9: "scene7_final_punch_empty_chairs.jpg",
}

manifest = ProjectManifest.model_validate(json.loads((PROJ / "manifest.json").read_text(encoding="utf-8")))

beats = []
for beat in manifest.beats:
    scene = SCENE_BY_BEAT[beat.index]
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
print("beats:", len(manifest.beats))
