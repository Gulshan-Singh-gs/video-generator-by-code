"""Stage one hero (real 512x768 Perchance image) per Episode 2 scene into
assets/ep02_real/, named to match the beat->scene mapping in
rebuild_scene_ep02.py. Heroes: img_0 from each scene folder; scene 7 uses
the already-decoded scene7_v1.jpg.
"""
import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\Code66\IDEs\Qwen\johananimation")
FIX = ROOT / "_ep02_fix"
DEST = ROOT / "assets" / "ep02_real"
DEST.mkdir(parents=True, exist_ok=True)

HEROES = {
    # target real -> source file (relative to FIX)
    "scene1_dining_hook.jpg": FIX / "scene1" / "img_0.jpg",
    "scene2_library_familiarity.jpg": FIX / "scene2" / "img_0.jpg",
    "scene3_envy_concealed.jpg": FIX / "scene3" / "img_0.jpg",
    "scene4_law_reveal_manuscript.jpg": FIX / "scene4" / "img_0.jpg",
    "scene5_strategic_chess.jpg": FIX / "scene5" / "img_0.jpg",
    "scene6_application_handshake.jpg": FIX / "scene6" / "img_0.jpg",
    "scene7_final_punch_empty_chairs.jpg": FIX / "scene7_v1.jpg",
}

for name, src in HEROES.items():
    if not src.exists():
        print("MISSING", name, src)
        continue
    shutil.copy2(src, DEST / name)
    print("staged", name, src.stat().st_size, "bytes")
