---
name: rdcas-3-0
description: RDCAS 3.0 — Cinematic Production Architecture. Governs directed filmmaking, 5-layer scene composition, 8 production laws, and independent artistic criticism.
---

# RDCAS 3.0 — Cinematic Production Architecture

**Mandate:** Every Short must feel deliberately directed, not automatically assembled. A video is **never** finished merely because it rendered; it must pass independent technical, visual, and artistic evaluation (`>= 8.5 / 10`).

## 7-Stage Production Pipeline & Mandatory Outputs
1. **Director:** Production constitution and brand bible (`RDCAS/BRAND_BIBLE.md`)
2. **Brief:** Story and creative brief (`projects/<slug>/script.txt`)
3. **Narrative:** Verified script, beat psychology, and retention map (`m01_script_planner.py`)
4. **Visual Bible:** Reference index, character profiles, and visual rules (`config/character_bible.json`, `downloads/`)
5. **Cinematic Board:** Shot specifications (`CinematographySpec`) and storyboard previews
6. **Animation Studio:** 5-layer scene renders, Google AI Studio voiceover (`2.5 Pro Preview` + `Charon`), and sound mix
7. **Quality & Release:** Independent evaluation (`m08_artistic_critic.py`), up to 3 targeted revisions, and human review

## Quality States (Law 8)
1. `render_completed`
2. `technically_validated`
3. `visually_inspected`
4. `artistically_approved`
5. `human_approved`
