import pytest
from pydantic import ValidationError

from motion_graphics.schemas import Storyboard, Scene, VisualElement, Resolution


def _el(**kw):
    base = dict(element_id="e1", type="section_title", template="section_title",
                content="Title", start=1.0, duration=2.0,
                animation="fade_in", layout="center")
    base.update(kw)
    return VisualElement(**base)


def test_valid_storyboard_parses():
    sb = Storyboard(
        video_duration=10.0, fps=30,
        resolution=Resolution(width=1080, height=1920),
        scenes=[Scene(scene_id="s1", start=0, end=8, visual_elements=[_el()])],
    )
    assert sb.schema_version == "1.0"
    assert sb.scenes[0].visual_elements[0].template == "section_title"


def test_empty_storyboard_valid():
    sb = Storyboard(video_duration=10.0)
    assert sb.scenes == []


def test_negative_duration_rejected():
    with pytest.raises(ValidationError):
        _el(duration=-1.0)


def test_element_before_scene_rejected():
    with pytest.raises(ValidationError):
        Storyboard(
            video_duration=10.0,
            scenes=[Scene(scene_id="s1", start=5, end=8, visual_elements=[_el(start=1.0)])],
        )


def test_element_exceeds_scene_rejected():
    with pytest.raises(ValidationError):
        Storyboard(
            video_duration=10.0,
            scenes=[Scene(scene_id="s1", start=0, end=3, visual_elements=[_el(start=1.0, duration=3.0)])],
        )


def test_scene_end_le_start_rejected():
    with pytest.raises(ValidationError):
        Scene(scene_id="s1", start=5, end=5)
