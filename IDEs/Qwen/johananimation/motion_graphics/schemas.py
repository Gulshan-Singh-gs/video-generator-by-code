"""Versioned data contract for the motion-graphics subsystem.

The schema is independent of provider-specific response formats. Times are in
seconds relative to the full video timeline.
"""
from __future__ import annotations

from enum import Enum
from typing import Dict, List, Optional

from pydantic import BaseModel, Field, model_validator


class Resolution(BaseModel):
    width: int = Field(default=1080, gt=0)
    height: int = Field(default=1920, gt=0)


class LayoutPreset(str, Enum):
    center = "center"
    upper_third = "upper_third"
    lower_third = "lower_third"
    left_column = "left_column"


class VisualElement(BaseModel):
    """A single graphic element. `type` and `template` come from the registry."""

    element_id: str = Field(min_length=1)
    type: str
    template: str
    content: Optional[str] = None
    # Arbitrary template payload, e.g. date/label for historical_date,
    # items for timeline, bars/values for infographic, relations for diagram.
    data: Dict[str, object] = Field(default_factory=dict)
    start: float = Field(ge=0.0)
    duration: float = Field(gt=0.0)
    animation: str = "fade_in"
    layout: str = "lower_third"
    # Elements that assert facts (timeline, historical_date, infographic,
    # diagram) must be grounded in the source material.
    requires_grounding: bool = False


class Scene(BaseModel):
    scene_id: str = Field(min_length=1)
    start: float = Field(ge=0.0)
    end: float = Field(gt=0.0)
    purpose: str = ""
    emotional_intensity: int = Field(default=3, ge=1, le=5)
    visual_elements: List[VisualElement] = Field(default_factory=list)

    @model_validator(mode="after")
    def _check_order(self) -> "Scene":
        if self.end <= self.start:
            raise ValueError(f"scene {self.scene_id}: end must be > start")
        return self


class Storyboard(BaseModel):
    schema_version: str = "1.0"
    video_id: Optional[str] = None
    video_duration: float = Field(ge=0.0)
    fps: int = Field(default=30, gt=0)
    resolution: Resolution = Field(default_factory=Resolution)
    source_reference: str = ""
    # Grounding vocabulary: every factual string must be traceable to these.
    source_terms: List[str] = Field(default_factory=list)
    scenes: List[Scene] = Field(default_factory=list)

    @model_validator(mode="after")
    def _validate(self) -> "Storyboard":
        for scene in self.scenes:
            for el in scene.visual_elements:
                if el.start < scene.start:
                    raise ValueError(f"{el.element_id}: element starts before its scene")
                if el.start + el.duration > scene.end:
                    raise ValueError(f"{el.element_id}: element exceeds its scene end")
                # allow element start==scene end? reject
                if el.start >= scene.end:
                    raise ValueError(f"{el.element_id}: element starts at/after scene end")
        return self


class RenderOverlay(BaseModel):
    """A fully-resolved, validated overlay ready for rendering."""

    element: VisualElement
    scene_id: str
    canvas_width: int = Field(gt=0)
    canvas_height: int = Field(gt=0)
    fps: int = Field(gt=0)
    animation: str
    template: str


def seconds_to_frames(seconds: float, fps: int) -> int:
    """Deterministic seconds->frame conversion (rounded to nearest frame)."""
    return int(round(seconds * fps))


def frames_to_seconds(frame_index: int, fps: int) -> float:
    return frame_index / fps if fps else 0.0


def round_to_frame_seconds(seconds: float, fps: int) -> float:
    """Snap a time to the nearest frame boundary (avoids float drift)."""
    return frames_to_seconds(seconds_to_frames(seconds, fps), fps)
