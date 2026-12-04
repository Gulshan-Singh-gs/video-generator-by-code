# IMPLEMENTATION PLAN — Additive Motion-Graphics Subsystem (Stage B)

Status: Plan only — **no system file has been modified.** Build begins only after the user's explicit go-ahead.

---

## 1. Goal

Add a self-contained, opt-in `motion_graphics/` package that generates documentary-style title/date/lower-third/keyword/timeline/infographic/diagram overlays from a validated storyboard and composites them onto an existing rendered MP4. The existing OPVE pipeline stays byte-for-byte intact and is never invoked by the subsystem.

## 2. New files/folders (all under `motion_graphics/`)

```
motion_graphics/
    __init__.py            # no side effects on import
    config.py              # MOTION_* env namespace, defaults, lazy provider factory
    schemas.py             # Pydantic storyboard + rendered-overlay schemas (versioned)
    registry.py            # SUPPORTED_TEMPLATES / SUPPORTED_ANIMATIONS / layout presets
    validator.py           # local final-authority validation + timing/factual grounding
    director.py            # Gemini storytelling director -> storyboard
    planner.py             # NVIDIA NIM motion-design planner -> validated element plan
    renderer.py            # Pillow RGBA overlay asset generation (transparent)
    compositor.py          # FFmpeg overlay composition (new output only) + image parallax
    adapters/
        __init__.py
        base.py            # provider protocol (offline/stub included)
        gemini_adapter.py  # google-genai (optional import)
        nvidia_adapter.py  # openai-compatible NIM (optional import)
    providers/
        __init__.py        # lazy client construction only
    templates/
        __init__.py        # template->animation mapping registry
        engine.py          # per-template draw functions
    cache/.gitkeep         # prompt-hash response cache (job-local)
    cli.py                # python -m motion_graphics <audit|plan|validate|render|compose>
    requirements-motion.txt  # optional deps (NOT installed here)
    .env.example          # placeholder names only, no secrets
    examples/sample_storyboard.json
    tests/                # pytest suite (isolation, schema, validation, timing, render, regression)
    UPGRADE_AUDIT.md      # (created, Stage A)
    IMPLEMENTATION_PLAN.md  # (this file)
    TEST_REPORT.md        # produced in Stage D
    INTEGRATION_PROPOSAL.md  # produced in Stage E (not to be applied)
```

## 3. Existing files the subsystem will READ (never write)

- `projects/<slug>/manifest.json` → beats/timing/text/duration/resolution/fps
- `projects/<slug>/words.json` → caption timing (reference only, untouched)
- `projects/<slug>/amplitude.json` → optional mood reference
- `config/channel_profile.json` → brand palette / safe zone / typography
- `projects/<slug>/final.mp4` → base video for optional compositing (read-only input)
- `_ep0X_fix/plates/sceneN/hero.jpg` → optional parallax source (copies only)

## 4. Existing files proposed to CHANGE

**None during the isolated build.** The only conceivable future touchpoint is an optional post-render wrapper (Stage E integration proposal). No existing source, config, dependency, or output will be modified, renamed, or replaced. No new default entry-point behavior is added.

## 5. Dependencies policy

- Core deps already present: `pydantic`, `pillow` (needs `ll`? no — Pillow only).
- Optional provider deps (declared in `requirements-motion.txt`, **not** installed here, not added to `requirements.txt`): `google-genai`, `openai` (NIM-compatible), `python-dotenv`.
- No package is installed, upgraded, or replaced during this work. Provider-offline mode works with zero new deps.

## 6. Feature-flag isolation (default OFF)

- `MOTION_GRAPHICS_ENABLED` defaults to `false`.
- Importing `motion_graphics` performs **no** network calls, file writes, provider initialization, FFmpeg execution, or global state mutation.
- The old entry point (`src.cli`, `run_episode.py`) is untouched and never imports the subsystem.
- Missing/invalid flag ⇒ original pipeline behavior unchanged.

## 7. How the old pipeline stays unchanged (regression)

- Capture baseline of `projects/ep03_master/final.mp4` (ffprobe: duration, resolution, fps, audio streams) before build; re-verify after subsystem is present with flag off.
- Import-isolation tests assert no side effects.

## 8. Rollback

- Remove only `motion_graphics/` and its output/cache dirs. No shared cleanup, no dep changes, no edits to existing files. Original entry points remain available.

## 9. Stage sequence (gated)

| Stage | Deliverable | Gate |
| --- | --- | --- |
| A | `UPGRADE_AUDIT.md` | done |
| B | `IMPLEMENTATION_PLAN.md` | done |
| C | Build isolated package | **wait for go-ahead** |
| D | Independent tests + `TEST_REPORT.md` | after C |
| E | `INTEGRATION_PROPOSAL.md` only (no wiring) | after D, review |
