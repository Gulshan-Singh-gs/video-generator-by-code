"""Command-line interface for the motion-graphics subsystem.

Usage:  python -m motion_graphics <audit|plan|validate|render|compose> ...
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from motion_graphics.compositor import compose
from motion_graphics.config import MotionConfig
from motion_graphics.director import build_offline_storyboard
from motion_graphics.planner import plan_overlays
from motion_graphics.schemas import Storyboard
from motion_graphics.validator import validate_storyboard

ROOT = Path(__file__).resolve().parent.parent


def _load_storyboard(path: Path) -> Storyboard:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and data.get("schema_version"):
        sb = Storyboard.model_validate(data)
        validate_storyboard(sb, strict=True)
        return sb
    # manifest-like beats container
    beats = data.get("beats") or data.get("scenes") or []
    return build_offline_storyboard(
        beats,
        video_id=data.get("project_slug"),
        video_duration=float(data.get("duration_seconds") or 0),
        fps=int(data.get("fps") or 30),
        width=int(data.get("width") or 1080),
        height=int(data.get("height") or 1920),
    )


def cmd_audit(_args) -> int:
    cfg = MotionConfig.from_env()
    print("Motion Graphics subsystem — config probe")
    print(f"  enabled: {cfg.enabled}")
    print(f"  gemini key configured: {'yes' if cfg.gemini_api_key else 'no'}")
    print(f"  gemini model configured: {'yes' if cfg.gemini_model else 'no'}")
    print(f"  nvidia key configured: {'yes' if cfg.nvidia_api_key else 'no'}")
    print(f"  nvidia model configured: {'yes' if cfg.nvidia_model else 'no'}")
    print(f"  cache enabled: {cfg.cache_enabled}")
    print(f"  output dir: {cfg.effective_output_dir(ROOT)}")
    print(f"  project root: {ROOT}")
    return 0


def cmd_plan(args) -> int:
    sb = _load_storyboard(Path(args.input))
    out = args.out or "-"
    payload = sb.model_dump_json(indent=2)
    if out == "-":
        print(payload)
    else:
        Path(out).write_text(payload, encoding="utf-8")
        print(f"plan written: {out}")
    return 0


def cmd_validate(args) -> int:
    sb = _load_storyboard(Path(args.plan))
    result = validate_storyboard(sb, strict=False)
    print(f"valid: {result.ok}")
    for e in result.errors:
        print(f"  ERROR: {e}")
    for w in result.warnings:
        print(f"  WARN: {w}")
    return 0 if result.ok else 1


def cmd_render(args) -> int:
    from motion_graphics.renderer import render_overlay_sequence, render_static_png
    sb = _load_storyboard(Path(args.plan))
    validate_storyboard(sb, strict=True)
    cfg = MotionConfig.from_env()
    overlays = plan_overlays(sb, cfg)
    out_root = Path(args.out_dir) if args.out_dir else cfg.effective_output_dir(ROOT)
    job = args.job or "render"
    workdir = out_root / job
    workdir.mkdir(parents=True, exist_ok=True)
    rendered = []
    for ov in overlays:
        if ov.animation != "none" or ov.template == "image_parallax":
            render_overlay_sequence(ov, workdir / ov.element.element_id)
            rendered.append({"element_id": ov.element.element_id, "kind": "sequence"})
        else:
            render_static_png(ov, workdir / f"{ov.element.element_id}.png")
            rendered.append({"element_id": ov.element.element_id, "kind": "static"})
    report = out_root / job / "rendered_assets.json"
    report.write_text(json.dumps(rendered, indent=2), encoding="utf-8")
    print(f"rendered {len(rendered)} overlay assets -> {workdir}")
    return 0


def cmd_compose(args) -> int:
    sb = _load_storyboard(Path(args.plan))
    validate_storyboard(sb, strict=True)
    cfg = MotionConfig.from_env()
    overlays = plan_overlays(sb, cfg)
    out_root = Path(args.out_dir) if args.out_dir else cfg.effective_output_dir(ROOT)
    output = compose(Path(args.base_video), overlays, out_root, job_id=args.job)
    print(f"composed: {output}")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="motion_graphics")
    sub = parser.add_subparsers(dest="command", required=True)

    p_audit = sub.add_parser("audit", help="probe configuration (no secrets)")
    p_audit.set_defaults(func=cmd_audit)

    p_plan = sub.add_parser("plan", help="normalize input into a storyboard")
    p_plan.add_argument("--input", required=True, help="storyboard or manifest JSON")
    p_plan.add_argument("--out", default="-", help="output JSON path or '-' for stdout")
    p_plan.set_defaults(func=cmd_plan)

    p_validate = sub.add_parser("validate", help="validate a storyboard")
    p_validate.add_argument("--plan", required=True, help="storyboard JSON path")
    p_validate.set_defaults(func=cmd_validate)

    p_render = sub.add_parser("render", help="render overlay assets")
    p_render.add_argument("--plan", required=True)
    p_render.add_argument("--out-dir", required=True)
    p_render.add_argument("--job", default=None)
    p_render.set_defaults(func=cmd_render)

    p_compose = sub.add_parser("compose", help="composite overlays onto a video")
    p_compose.add_argument("--base-video", required=True, help="existing final MP4")
    p_compose.add_argument("--plan", required=True)
    p_compose.add_argument("--out-dir", required=True)
    p_compose.add_argument("--job", default=None)
    p_compose.set_defaults(func=cmd_compose)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
