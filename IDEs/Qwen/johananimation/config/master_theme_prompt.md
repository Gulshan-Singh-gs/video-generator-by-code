# Master Theme Prompt — Procedural Obsidian Niche Background (`theme.html`)

You are generating **Layer 0** of the Obsidian Procedural Video Engine (OPVE): a self-contained HTML/JS/Canvas (or Three.js) visual background (`theme.html`) tailored to the script's niche.

## 1. Aesthetic Invariants (Non-Negotiable)
- **Canvas Palette:** Deep obsidian base (`#050507` to `#0D0E12`). Never use bright white or saturated pastel backgrounds.
- **Vignette & Grain:** Include a subtle radial volumetric vignette darkening the edges and fine procedural film grain (deterministic per frame).
- **Niche Motif:** Encode the script's domain visually using abstract geometric/procedural motifs:
  - *Cryptography / Security:* rotating hexagonal lattices, hash-ring telemetry, subtle hex-grid pulses.
  - *Psychology / Philosophy / Noir:* slow-drifting architectural monoliths, pendulum arcs, fine neural/ink filaments.
  - *Finance / Macro / Systems:* orbital data rings, logarithmic gridlines, vector flow fields.
  - *Science / Space:* gravitational contour lines, starfield parallax, wave interference patterns.
- **Foreground Clearance:** Keep the center-lower and upper-center safe zones visually calm (low luminance, <= 12% contrast) so Layer 1 (speaker cutout), Layer 2 (captions), and Layer 3 (channel header) remain effortlessly readable.

## 2. Determinism Contract (Strict)
Every `theme.html` **MUST** obey these rules:
1. **Zero Wall-Clock APIs:** NEVER call `Date.now()`, `performance.now()`, `new Date()`, `requestAnimationFrame()`, or `Math.random()`.
2. **Seeded PRNG:** Use a deterministic PRNG (e.g., Mulberry32) seeded from a fixed constant or project seed.
3. **Pure `window.seek(t, audioAmplitude, mood)` Hook:**
   - `t`: elapsed time in seconds (`number >= 0`).
   - `audioAmplitude`: normalized RMS voiceover amplitude (`0.0` to `1.0`).
   - `mood`: current beat mood string (e.g., `"analytical"`, `"tense"`, `"ominous"`, `"climax"`).
   - Calling `window.seek(t, amp, mood)` in **any order** (forward, backward, or repeated) must produce the **exact same pixel output**.
4. **Canvas Sizing:** Support any viewport size (`1080x1920` or `1920x1080`) dynamically via `window.innerWidth` / `window.innerHeight`.
