# INTEGRATION_PROPOSAL — Motion Graphics (opt-in, NOT implemented)

This document is a proposal only. **No existing pipeline file is modified.**
No connection is wired in until you explicitly approve a specific option.

---

## What the subsystem is (for integration)

A separate, validated package at `motion_graphics/` that renders transparent overlays
from a storyboard and composites them onto an existing rendered MP4 via FFmpeg.
It never modifies the pipeline's source, inputs, or existing outputs.

## Proposed connection point (smallest opt-in)

Because the pipeline renders `projects/<slug>/final.mp4`, the cleanest integration
is a **separate post-processing command** that wraps the existing render — an
*additive* wrapper, not a change to any existing file.

### Option A (recommended): separate wrapper script — zero edits to existing files

- **New file only:** `run_motion_episode.py` (or `src/m_extras_compositor.py`) at project root.
- It would:
  1. run the existing `python -m src.cli render --project <slug>` exactly as today
     (or accept an existing `final.mp4`);
  2. build a storyboard from `projects/<slug>/manifest.json` (beats → safe minimal board);
  3. call `motion_graphics.compositor.compose(final_mp4, overlays, out_dir, job_id=...)`;
  4. return the new `*_motion_preview.mp4`, leaving `final.mp4` untouched.
- **Feature flag:** reads `MOTION_GRAPHICS_ENABLED`; if false/missing, the wrapper
  does nothing beyond the exact original render (original behavior preserved).

### Existing-file changes

- **None required.** Option A needs only new files. No existing source, config,
  dependency, or default is modified.
- If you prefer an explicit invocation inside `run_episode.py`, that would be an
  edit to `run_episode.py` (in `_assemble_and_render`, after `final.mp4` is
  produced). That is the only existing file we would touch, and only with your
  explicit approval.

## How disabling/rollback restores original behavior

- Set `MOTION_GRAPHICS_ENABLED=false` → wrapper performs the original render only.
- Remove the new wrapper file + the `motion_graphics/` folder → the original
  `src.cli render` / `run_episode.py` flow is byte-identical (no edits to it exist).

## Evidence that integration does not alter the default pipeline

- `test_feature_isolation.py`: importing the package causes no file writes, no
  network, no provider init, no MoviePy mutation; `src/cli.py` and
  `run_episode.py` were asserted to contain no reference to `motion_graphics`.
- `test_regression_baseline.py`: base video bit-for-bit unchanged after compose;
  all new output goes to a separate directory with unique names.
- Full suite: 34 passed.

## What I need from you to integrate

1. Choose Option A (wrapper) or the explicit `run_episode.py` hook.
2. If `run_episode.py` hook: confirm the exact parent (after `final.mp4`
   exists, before the RDCAS critique step) is acceptable.
3. Approve optional `google-genai` / `openai` / `python-dotenv` install if you
   want live Gemini/NIM planning (otherwise offline mode is used).
4. Provide a safe copied fixture (or approval to use `projects/<slug>/final.mp4`)
   for a production regression run.

I will not wire anything until you approve a specific option.
