"""m06_compositor_shell: Injects Layer 0 (theme.html) + Layer 1-3 + manifest into renderable bundle."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import List

from src.models import AmplitudeEnvelope, ChannelProfile, ProjectManifest, WordTimestamp

TEMPLATES_DIR = Path("templates")


def build_standalone_theme_html(theme_js_code: str, niche: str) -> str:
    """Create a standalone Layer 0 theme.html preview file conforming to master_theme_prompt.md."""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>Obsidian Theme — {niche}</title>
  <style>
    html, body {{ margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden; background: #050507; }}
    canvas {{ display: block; width: 100vw; height: 100vh; }}
  </style>
</head>
<body>
  <canvas id="bg"></canvas>
  <script>
{theme_js_code}
  </script>
  <script>
    (function () {{
      const canvas = document.getElementById("bg");
      const ctx = canvas.getContext("2d");
      function resize() {{ canvas.width = window.innerWidth; canvas.height = window.innerHeight; }}
      resize();
      window.seek = function (t, amp, mood) {{
        window.renderObsidianTheme(canvas, ctx, Number(t) || 0, Number(amp) || 0, mood || "dark_ambient", {json.dumps(niche)}, "#D4AF37");
      }};
      window.seek(0, 0, "dark_ambient");
    }})();
  </script>
</body>
</html>
"""


def assemble_compositor_bundle(
    manifest: ProjectManifest,
    channel_profile: ChannelProfile,
    words: List[WordTimestamp],
    amplitude: AmplitudeEnvelope,
    project_dir: Path,
    templates_dir: Path = TEMPLATES_DIR,
) -> Path:
    """Assemble self-contained 4-layer render_bundle/index.html for headless frame capture."""
    bundle_dir = project_dir / "render_bundle"
    bundle_assets = bundle_dir / "assets"
    bundle_assets.mkdir(parents=True, exist_ok=True)

    # Layer 0 theme JS
    default_theme_js = (templates_dir / "default_obsidian_theme.js").read_text(encoding="utf-8")
    (bundle_dir / "theme.js").write_text(default_theme_js, encoding="utf-8")

    # Write standalone Layer 0 theme.html in project workspace if not customized
    theme_html_path = project_dir / "theme.html"
    if not theme_html_path.exists():
        theme_html_path.write_text(build_standalone_theme_html(default_theme_js, manifest.niche), encoding="utf-8")

    # Copy Layer 1 character cutouts into bundle/assets/ and rewrite paths to relative URLs
    bundled_beats = []
    for i, beat in enumerate(manifest.beats):
        if beat.character_image_path:
            src_img = Path(beat.character_image_path)
            if src_img.exists():
                dst_name = f"char_{i}_{src_img.name}"
                dst_img = bundle_assets / dst_name
                if not dst_img.exists():
                    shutil.copy2(src_img, dst_img)
                bundled_beats.append(beat.model_copy(update={"character_image_path": f"assets/{dst_name}"}))
                continue
        bundled_beats.append(beat)

    bundled_manifest = manifest.model_copy(update={"beats": bundled_beats})

    inject_script = (
        "<script>\n"
        f"window.OPVE_CHANNEL = {channel_profile.model_dump_json()};\n"
        f"window.OPVE_MANIFEST = {bundled_manifest.model_dump_json()};\n"
        f"window.OPVE_WORDS = {json.dumps([w.model_dump() for w in words])};\n"
        f"window.OPVE_AMPLITUDE = {amplitude.model_dump_json()};\n"
        "</script>"
    )

    base_html = (templates_dir / "base_compositor.html").read_text(encoding="utf-8")
    final_html = base_html.replace("<!--OPVE_DATA_INJECT-->", inject_script)

    bundle_index = bundle_dir / "index.html"
    bundle_index.write_text(final_html, encoding="utf-8")
    return bundle_index
