# Motion Graphics Subsystem (additive, opt-in)

A self-contained, optional visual-storytelling layer for the OPVE / 48-Laws
video pipeline. It creates documentary-style overlays (titles, date cards,
lower thirds, keywords, timelines, infographics, diagrams, subtle image
movement) and composites them onto an **existing rendered MP4**.

Everything lives in this `motion_graphics/` folder. **The existing pipeline is
not modified, imported, or invoked by this subsystem.** It is disabled by
default (`MOTION_GRAPHICS_ENABLED=false`).

## Safety / isolation guarantees

- Importing the package has **no side effects**: no network, no file writes,
  no provider initialization, no MoviePy/global mutation.
- No existing source, configuration, dependency, media, or output is changed.
- No package is installed by this subsystem (see `requirements-motion.txt`).
- AI provider calls happen **only** when you explicitly run the feature with
  keys configured; output is validated before rendering (fail-closed).
- All renders are written to a dedicated output directory with unique filenames
  (`_motion_preview.mp4`); existing files are never overwritten.
- The original audio stream and video properties are preserved; captions are
  untouched.

## Setup

No install is required for offline use (`pydantic` and `pillow` are already
present in the environment). For the optional Gemini/NIM providers, install
only after approval:

```
.venv\Scripts\python.exe -m pip install -r motion_graphics\requirements-motion.txt
```

Configure via environment variables (see `.env.example`), e.g.:

```
MOTION_GRAPHICS_ENABLED=false
MOTION_GEMINI_API_KEY=...
MOTION_GEMINI_MODEL=...
MOTION_NVIDIA_API_KEY=...
MOTION_NVIDIA_MODEL=...
MOTION_OUTPUT_DIR=...          # default: motion_graphics/output
```

## Command-line interface

```
python -m motion_graphics --help
python -m motion_graphics audit
python -m motion_graphics plan   --input <storyboard.json|manifest.json>
python -m motion_graphics validate --plan <storyboard.json>
python -m motion_graphics render  --plan <storyboard.json> --out-dir <dir>
python -m motion_graphics compose --base-video <final.mp4> --plan <storyboard.json> --out-dir <dir>
```

- `plan` accepts either a storyboard (has `schema_version`) or an existing
  pipeline `manifest.json` (uses its `beats` to build a safe minimal board).
- `compose` is the only command that produces a video; it reads the base video
  read-only and writes a new `_motion_preview.mp4`.

## Supported templates

`dramatic_reveal`, `keyword_emphasis`, `historical_date`, `lower_third`,
`image_parallax`, `timeline`, `infographic`, `diagram`, `section_title`,
`minimal` (no graphic).

Supported animations: `fade_in`, `fade_out`, `slide_up/down/left/right`,
`scale_in`, `line_draw`, `counter_reveal`, `dramatic_reveal`,
`image_parallax`, `none`.

## Factual grounding

Templates that assert facts (`historical_date`, `timeline`, `infographic`,
`diagram`) require every displayed string to be traceable to `source_terms`
in the storyboard. Ungrounded plans are rejected before rendering.

## Tests

```
.venv\Scripts\python.exe -m pytest motion_graphics\tests -q
```

See `TEST_REPORT.md` for results. Integration is proposed separately in
`INTEGRATION_PROPOSAL.md` and is not implemented without approval.

## Rollback

Delete only this `motion_graphics/` folder (and its output/cache subfolders).
No other change is required; the original pipeline is untouched.
