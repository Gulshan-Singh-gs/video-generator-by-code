# Obsidian Procedural Video Engine (OPVE)

A zero-cost, 100% programmatic, CPU-viable video generation pipeline. Every frame is deterministically rendered via procedural HTML5 Canvas, alpha-matted character sprites, word-timed kinetic captions, and FFmpeg audio/video synthesis.

## Architecture Overview

### 4-Layer Visual Stack
- **Layer 0 — Procedural Obsidian Niche Background (`theme.html`):** Deterministic HTML5 Canvas scene (`#050507`–`#0D0E12`) driven by `window.seek(t, audioAmplitude, mood)`.
- **Layer 1 — Consistent Speaker Cutout:** Generated via Pollinations AI (`flux`, fixed seed, `enhance=false`) or Perchance Playwright automation using `config/character_bible.json`, isolated onto transparent PNG via CPU `rembg`/chromakey, and animated with deterministic micro-breathing and audio-reactive pulse.
- **Layer 2 — Word-Timed Kinetic Captions:** Millisecond-accurate word timestamps (`words.json`) from CPU `faster-whisper` forced alignment, rendered in the lower-middle safe zone.
- **Layer 3 — Top Channel Identity Overlay:** Persistent minimalist header configured via `config/channel_profile.json`.

### Dual Audio Engine
- **Track A — Voiceover:** Playwright automation targeting Google AI Studio TTS with a persistent local browser profile (`auth/browser_profile/`), plus `--mock` mode for offline/CI testing. Extracts 48kHz mono `.wav`, `amplitude.json`, and `words.json`.
- **Track B — Dynamic Prestored Music:** Indexes `assets/music/` into `assets/music/music_catalog.json` (mood, BPM, key/pitch, RMS). Selects mood-matched segments, applies equal-power crossfades, concurrent pitch modulation (FFmpeg `rubberband` / `asetrate`+`atempo`), and speech-keyed sidechain ducking (`sidechaincompress`).

## Quickstart

```powershell
# 1. Activate environment
.venv\Scripts\activate

# 2. Index local music library (auto-generates sample stems if empty in dev)
python -m src.cli index-music

# 3. (Optional, one-time) Login to Google AI Studio persistent profile
python -m src.cli login

# 4. Build a project from script
python -m src.cli build --project demo_obsidian --niche "cryptography" --script-file path/to/script.txt --mock

# 5. Render deterministic MP4
python -m src.cli render --project demo_obsidian
```

## CLI Commands
- `python -m src.cli init --project <slug>` — Initialize a project workspace under `projects/<slug>/`.
- `python -m src.cli index-music` — Scan `assets/music/` and generate `assets/music/music_catalog.json`.
- `python -m src.cli login` — Launch headed Playwright browser to persist Google AI Studio session in `auth/browser_profile/`.
- `python -m src.cli build --project <slug> --niche <niche> [--script-file <path>] [--mock]` — Run planning, voiceover, alignment, character generation, music scoring, and compositor bundling.
- `python -m src.cli render --project <slug>` — Render frames deterministically via headless Playwright `window.seek(t)` piped to FFmpeg rawvideo stdin + audio mux -> `final.mp4`.
