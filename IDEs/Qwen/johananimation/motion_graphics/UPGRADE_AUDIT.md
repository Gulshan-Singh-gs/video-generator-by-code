# UPGRADE AUDIT — Read-only Project Audit

Date: 2026-12-04
Author: AI coding agent (additive motion-graphics upgrade)
Scope: Safety-brief Stage A. Read-only investigation. No existing file was modified.

---

## 1. Project identity

- **Project root:** `C:\Users\Code66\IDEs\Qwen\johananimation`
- **Pipeline name (README):** "Obsidian Procedural Video Engine (OPVE)" — the *48 Laws / johananimation* batch engine.
- **Execution environment:** Python virtualenv at `.venv\Scripts\python.exe` (confirmed present). FFmpeg confirmed on host PATH (`ffmpeg` invoked by name by the renderer).
- **Entry points:**
  - `python -m src.cli init|build|render|index-music|login` (primary CLI; see `src/cli.py`).
  - `run_episode.py` — higher-level orchestration wrapper (script → build → beat/scene remap → assemble → render → RDCAS critique → deliver MP4).
  - `gen_episode_plates.py`, `gen_scene_images.py`, `rebuild_scene.py` — standalone helpers.
- **Module layout:** `src/` package contains pipeline stages `m01…m08` plus `models.py` and `cli.py`.

## 2. Stack and dependencies

- **Runtime stack:** Python 3, Playwright headless Chromium (HTML5 Canvas procedural rendering), FFmpeg (libx264 + AAC), faster-whisper word alignment, `rembg`/chromakey matting. **MoviePy is not used** by this pipeline.
- **requirements.txt (existing):** `pydantic>=2.7`, `click`, `rich`, `playwright`, `httpx`, `pillow`, `numpy`, `scipy`, `soundfile`, `faster-whisper`, `rembg`, `onnxruntime`, `pytest>=8.2`. Some of these satisfy the brief's optional dependency list (`pydantic`, `pillow`). Not present yet: `google-genai`, `openai`, `python-dotenv` (optional, not installed — see plan).

## 3. Data model and artifacts

Source of truth is `src/models.py` (Pydantic) plus per-project JSON artifacts under `projects/<slug>/`:

- **`manifest.json`** → `ProjectManifest`:
  - `project_slug`, `niche`, `script_text`, `duration_seconds`, `width`, `height` (1080×1920 vertical), `fps` (30), media paths, `quality_state`, `music_segments[]`.
  - **`beats[]`** → `Beat`: `beat_id`, `index`, `text` (narration sentence), `start_time`, `end_time`, `mood`, `intensity` (0..1), `expression`, `character_image_path` (scene plate hero image), `cinematography` (composition, movement, distance…).
- **`words.json`** → `WordTimestamp[]` (`word`, `start`, `end`) — word-level caption timing.
- **`amplitude.json`** → `AmplitudeEnvelope` (`hop_seconds`, `duration_seconds`, `values`).
- **`config/channel_profile.json`** → `ChannelProfile`: `channel_name`, `accent_hex` (`#D4AF37`), `secondary_accent_hex`, `text_hex`, `muted_text_hex`, `width/height/fps`, `safe_zone` (top/bottom/left/right px), `caption_style`.
- **`theme.html`**, **`render_bundle/index.html`** — rendered canvas bundle.
- **Rendered output:** `projects/<slug>/final.mp4` (H.264 yuv420p, AAC, `-shortest`, `+faststart`), 1080×1920@30fps. Compositing by the renderer pipes Playwright `seek(t)` screenshots to FFmpeg `image2pipe` + audio mux.

## 4. How the brief's assumed inputs map to reality

| Brief assumption | Actual pipeline | Adaptation |
| --- | --- | --- |
| MoviePy timeline | HTML5 Canvas + Playwright + FFmpeg | Motion-graphics subsystem targets the **final MP4** (post-render overlay), not MoviePy clips |
| "Slideshow images" | `beats[i].character_image_path` scene plates + procedural background | Use validated beat timing/text as storyboard source; plates available for optional parallax |
| Narration | `manifest.script_text` + per-beat `text` | Director reads beats |
| Captions sync | `words.json` | Subsystem leaves captions untouched (separate layer) |
| Scene timings | `Beat.start_time/end_time` | Primary timing source |
| Brand | `ChannelProfile` | Palette/typography/safe-zone reuse |

## 5. Provider / secret landscape

- **No `.env` file exists** in the project root (checked).
- **No Python API client exists yet** for Gemini or NVIDIA NIM; no `os.environ`/`getenv`/`dotenv` usage in any `*.py`. Provider usage today is only Google AI Studio TTS via a headed Playwright browser during `build`.
- Therefore the new subsystem will introduce its **own** opt-in env namespace (`MOTION_*`) via a self-contained `config.py` + copy `.env.example`; it will not touch existing configuration or defaults.

## 6. Output/naming convention

- Existing outputs live under `projects/<slug>/` (`final.mp4`, `words.json`, `amplitude.json`, `render_bundle/`).
- Motion-graphics outputs must go to a **separate** working/output root (e.g. `motion_graphics/output/<job>/`) and use a distinct suffix (`_motion_preview.mp4`), never overwriting existing files.

## 7. Tests / sample inputs

- No test suite exists today (`pytest` is declared but no `tests/` package was found). The project has rich real fixtures: `projects/ep03_master/` (complete 47.45s manifest + words/amplitude/bundle) and `_ep03_fix/plates/`, `_ep04_fix/plates/` (scene plates).
- Regression baseline for the old pipeline: capture `projects/ep03_master/final.mp4` metadata (duration, resolution, fps, audio) as the no-change baseline. The subsystem build does **not** run the production pipeline.

## 8. Execution command (existing pipeline)

```
.venv\Scripts\python.exe -m src.cli build --project <slug> --niche <niche> [--script-file <path>] [--mock] [--headed ...]
.venv\Scripts\python.exe -m src.cli render --project <slug>
# orchestrated end-to-end by: run_episode.py <script> <plate_dir> <slug>
```
Expected output: `projects/<slug>/final.mp4` plus intermediate `words.json`, `amplitude.json`, `manifest.json`, `render_bundle/index.html`.

## 9. Key constraints honored

- The motion-graphics subsystem is a **separate package**; it will be added as new files only.
- No existing source/config/output/asset will be modified, moved, renamed, or deleted.
- No existing dependency will be upgraded or replaced.
- No new package will be installed without explicit user approval (an optional `requirements-motion.txt` will be provided instead).

## 10. Risks / notes

- The brief's sample client code assumes `google-genai` and `openai`; these are **not installed**. The subsystem must fail gracefully when a provider key/package is missing (provider-offline mode with a manual storyboard remains fully functional).
- Bounded provider timeouts/retries and prompt-hash caching are required to keep optional runs frugal.
