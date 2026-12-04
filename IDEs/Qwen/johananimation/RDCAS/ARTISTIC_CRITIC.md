# RDCAS 3.0 — Independent Artistic Critic

The Artistic Critic (`src/m08_artistic_critic.py`) is **independent** of the scene generator. It inspects actual rendered frames and audio—never assuming success from text logs alone.

## Inspection Protocol
1. Extract representative frames from every beat/scene plus consecutive frames for motion continuity.
2. Probe video/audio streams (`ffprobe`) and measure audio loudness/clipping (`volumedetect`).
3. Verify caption timing, character presence, and cinematography adherence.

## Creative Quality Rubric (Release Threshold: `8.5 / 10`)
- Narrative coherence (target `9/10`)
- Visual composition (target `9/10`)
- Character consistency (target `9/10`)
- Animation quality (target `8/10`)
- Typography and branding (target `9/10`)
- Sound design (target `8/10`)
- Audio-visual synchronization (target `9/10`)
- Overall artistic cohesion (target `9/10`)

## Revision Loop
- Maximum **3 targeted revision attempts** per scene.
- Revisions must be concrete and actionable (e.g., *"Beat 002 push-in is static; increase scale delta or switch pose"*), never generic (*"make it more cinematic"*).
