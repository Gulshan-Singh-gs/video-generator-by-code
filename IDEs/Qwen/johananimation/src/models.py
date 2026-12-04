"""Pydantic schemas for the Obsidian Procedural Video Engine (OPVE)."""

from __future__ import annotations

from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class SafeZone(BaseModel):
    top_px: int = 140
    bottom_px: int = 340
    left_px: int = 72
    right_px: int = 72


class CaptionStyle(BaseModel):
    words_per_line: int = 4
    font_size_px: int = 64
    active_scale: float = 1.08
    inactive_opacity: float = 0.48


class ChannelProfile(BaseModel):
    channel_name: str = "OBSIDIAN ARCHIVE"
    channel_handle: str = "@obsidianarchive"
    font_family: str = "Inter, 'Segoe UI', system-ui, sans-serif"
    mono_font_family: str = "'JetBrains Mono', Consolas, monospace"
    accent_hex: str = "#D4AF37"
    secondary_accent_hex: str = "#4A9EFF"
    text_hex: str = "#F4F4F6"
    muted_text_hex: str = "#8A8D98"
    width: int = 1080
    height: int = 1920
    fps: int = 30
    safe_zone: SafeZone = Field(default_factory=SafeZone)
    caption_style: CaptionStyle = Field(default_factory=CaptionStyle)


class CharacterBible(BaseModel):
    character_id: str = "obsidian_narrator_v1"
    identity_prompt: str
    negative_prompt: str = "text, watermark, signature, blurry, deformed"
    locked_seed: int = 420691337
    width: int = 768
    height: int = 1024
    backend_preference: Literal["pollinations", "perchance", "local_poses", "procedural"] = "local_poses"
    pose_dir: Optional[str] = None
    pollinations_model: str = "flux"
    enhance: bool = False
    matting_method: Literal["auto", "rembg", "chromakey"] = "auto"
    chromakey_tolerance: float = 0.22
    expression_presets: Dict[str, str] = Field(default_factory=dict)


class WordTimestamp(BaseModel):
    word: str
    start: float = Field(ge=0.0)
    end: float = Field(ge=0.0)
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)


class AmplitudeEnvelope(BaseModel):
    hop_seconds: float = Field(gt=0.0)
    duration_seconds: float = Field(ge=0.0)
    values: List[float] = Field(default_factory=list)


class CinematographySpec(BaseModel):
    """RDCAS 3.0 Law 2 intentional shot & camera specification."""
    composition: str = "rule_of_thirds"
    depth_layers: str = "foreground_character_midground_lattice_background_void"
    lighting: str = "obsidian_rim_chiaroscuro"
    perspective: Literal["eye_level", "low_angle", "high_angle"] = "eye_level"
    movement: Literal["push_in", "pull_back", "pan_left", "pan_right", "hold"] = "push_in"
    camera_distance: Literal["close_up", "medium", "wide"] = "medium"
    focus: str = "character_eyes"
    narrative_justification: str = "Establish psychological presence"


class Beat(BaseModel):
    beat_id: str
    index: int = Field(ge=0)
    text: str
    start_time: float = Field(default=0.0, ge=0.0)
    end_time: float = Field(default=0.0, ge=0.0)
    mood: str = "dark_ambient"
    intensity: float = Field(default=0.5, ge=0.0, le=1.0)
    pitch_shift_semitones: float = Field(default=0.0, ge=-6.0, le=6.0)
    expression: str = "neutral"
    character_prompt: str = ""
    character_image_path: Optional[str] = None
    cinematography: CinematographySpec = Field(default_factory=CinematographySpec)


class MusicTrack(BaseModel):
    track_id: str
    filename: str
    path: str
    mood: str
    bpm: float = Field(gt=0.0)
    key: str = "C minor"
    fundamental_hz: float = Field(default=130.81, gt=0.0)
    rms_db: float = -18.0
    duration_seconds: float = Field(gt=0.0)


class MusicCatalog(BaseModel):
    version: str = "1.0"
    tracks: List[MusicTrack] = Field(default_factory=list)


class MusicSegment(BaseModel):
    track_id: str
    source_path: str
    start_time: float = Field(ge=0.0)
    end_time: float = Field(ge=0.0)
    mood: str
    pitch_shift_semitones: float = 0.0
    crossfade_seconds: float = 0.75


QualityState = Literal[
    "render_completed",
    "technically_validated",
    "visually_inspected",
    "artistically_approved",
    "human_approved",
]


class CriticScorecard(BaseModel):
    """RDCAS 3.0 Independent Artistic Critic evaluation rubric (threshold >= 8.5)."""
    narrative_coherence: float = Field(ge=0.0, le=10.0)
    visual_composition: float = Field(ge=0.0, le=10.0)
    character_consistency: float = Field(ge=0.0, le=10.0)
    animation_quality: float = Field(ge=0.0, le=10.0)
    typography_and_branding: float = Field(ge=0.0, le=10.0)
    sound_design: float = Field(ge=0.0, le=10.0)
    audio_visual_sync: float = Field(ge=0.0, le=10.0)
    overall_cohesion: float = Field(ge=0.0, le=10.0)
    average_score: float = Field(ge=0.0, le=10.0)
    passed_threshold: bool = False
    quality_state: QualityState = "render_completed"
    actionable_revisions: List[str] = Field(default_factory=list)


class ProjectManifest(BaseModel):
    project_slug: str
    niche: str
    script_text: str
    duration_seconds: float = Field(default=0.0, ge=0.0)
    width: int = 1080
    height: int = 1920
    fps: int = 30
    voiceover_wav_path: Optional[str] = None
    mixed_audio_wav_path: Optional[str] = None
    words_json_path: Optional[str] = None
    amplitude_json_path: Optional[str] = None
    theme_html_path: Optional[str] = None
    bundle_html_path: Optional[str] = None
    final_mp4_path: Optional[str] = None
    quality_state: QualityState = "render_completed"
    beats: List[Beat] = Field(default_factory=list)
    music_segments: List[MusicSegment] = Field(default_factory=list)
