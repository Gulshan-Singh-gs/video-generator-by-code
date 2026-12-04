"""Generate all 7 real scene plates for an episode using gen_scene_images.py.

Usage:
    .venv\\Scripts\\python.exe gen_episode_plates.py <script> <plate_dir> [variants]
"""
import subprocess
import sys
from pathlib import Path

from episode_parser import parse_episode_script

ROOT = Path(r"C:\Users\Code66\IDEs\Qwen\johananimation")
GEN = ROOT / "gen_scene_images.py"
PY = ROOT / ".venv" / "Scripts" / "python.exe"


def generate_plates(script_path: Path, plate_dir: Path, variants: int = 3):
    ep = parse_episode_script(script_path)
    plate_dir.mkdir(parents=True, exist_ok=True)
    for sc in ep.scenes:
        scene_dir = plate_dir / f"scene{sc.number}"
        scene_dir.mkdir(parents=True, exist_ok=True)
        hero = scene_dir / "hero.jpg"
        if hero.exists():
            print(f"  scene{sc.number}: hero exists, skip")
            continue
        print(f"  scene{sc.number} ({sc.name[:20]}) generating...")
        cmd = [str(PY), str(GEN), sc.prompt, str(scene_dir), str(variants)]
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            print(r.stdout[-500:])
            print(r.stderr[-1500:])
            raise RuntimeError(f"scene {sc.number} generation failed")
        # promote variant 0 to hero
        v0 = scene_dir / "img_0.jpg"
        if v0.exists():
            shutil_copy(v0, hero)
        print(f"    -> {hero} {hero.stat().st_size if hero.exists() else 'MISSING'} bytes")


def shutil_copy(src, dst):
    import shutil
    shutil.copy2(src, dst)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("usage: gen_episode_plates.py <script> <plate_dir> [variants]")
        sys.exit(2)
    variants = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    generate_plates(Path(sys.argv[1]), Path(sys.argv[2]), variants)
