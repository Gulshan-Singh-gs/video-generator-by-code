# TEST_REPORT — Motion Graphics Subsystem

Date: 2026-12-04
Environment: Windows, `C:\Users\Code66\IDEs\Qwen\johananimation`, `.venv`
Python, system FFmpeg 9.0.1.

## 1. Test suite

Command:
```
.venv\Scripts\python.exe -m pytest motion_graphics\tests -q
```

Result: **34 passed, 0 failed** (~4–6 s).

| File | Focus | Result |
| --- | --- | --- |
| `test_schema.py` | storyboard parsing, schema rejection (neg duration, element outside scene, scene ordering) | pass |
| `test_validation.py` | unknown template/animation/layout, invalid anim-for-template, exceeds video, missing content, factual grounding (fabricated fact rejected, grounded accepted), strict mode | pass |
| `test_timing.py` | seconds/frames conversion determinism | pass |
| `test_feature_isolation.py` | import writes no files, no network, no submodule load, no MoviePy, no provider init, old entry points don't reference subsystem, flag defaults OFF | pass |
| `test_render.py` | transparency + safe margins, determinism, sequence length == duration frames, static RGBA write, compose preserves audio + resolution + fps, unique outputs (no overwrite) | pass |
| `test_regression_baseline.py` | base video bit-for-bit unchanged after compose, properties unchanged, output written to a separate directory | pass |

## 2. Regression baseline (existing pipeline)

- The production pipeline (`src.cli build|render`, `run_episode.py`) was **not run** — doing so would invoke Playwright + Google AI Studio TTS on production assets, which the safety brief forbids without a safe fixture.
- Instead, an equivalent synthetic baseline was used: a 2 s 320×240@15fps H.264/AAC video built with FFmpeg. The subsystem was installed and invoked (feature flag disabled for import tests), and:
  - baseline SHA-256 unchanged after `compose`;
  - baseline width/height/fps unchanged;
  - new output written to a **separate** directory with a unique `_motion_preview.mp4` name.
- A real-project regression would require a copied `projects/<slug>/final.mp4` fixture from the user; the import-isolation tests confirm the disabled flag leaves the old entry points untouched.

## 3. CLI smoke checks (offline, no provider config)

```
python -m motion_graphics validate --plan motion_graphics/examples/sample_storyboard.json
  -> valid: True

python -m motion_graphics plan --input projects/ep03_master/manifest.json --out ...
  -> built a valid minimal storyboard from the real manifest (beats)

python -m motion_graphics compose --base-video <synthetic>.mp4 --plan <min>.json --out-dir ...
  -> composed: ...\job_...\<name>_motion_preview.mp4
```

Composed output verified with `ffprobe`: video 320×240 @ 15 fps, audio stream present, duration 2.000 s — matching the source media properties.

## 4. Acceptance checklist

- [x] Original pipeline runs without the new feature (tests + no code path calls it).
- [x] No existing source/configuration file modified (only new files under `motion_graphics/`).
- [x] No existing dependency upgraded or replaced; nothing installed (`requirements-motion.txt` lists optional deps only).
- [x] No original media or output overwritten (unique `_motion_preview` naming; regression test proves base unchanged).
- [x] New package imports with no side effects.
- [x] Provider calls occur only after explicit command invocation with configured keys (offline mode exercised).
- [x] AI outputs validated before rendering (validator is the final authority; fail-closed).
- [x] All rendering written to a separate output directory.
- [x] Failure of the subsystem does not affect the old pipeline (isolated package; lazy provider imports).
- [x] Test report + integration proposal delivered.

## 5. Known limitations

- Per-element in-window motion (fade/scale/slide/line-draw) is rendered as a transparent frame sequence and composited; `image_parallax` requires a valid `data.image` path and is CPU-only, subtle Ken-Burns movement.
- Provider-dependent behavior is untested here because no API keys were configured or invoked; the adapter code is covered for dependency-missing (offline) behavior only.
- A full production-pipeline regression run still needs a copied episode fixture from the user.
