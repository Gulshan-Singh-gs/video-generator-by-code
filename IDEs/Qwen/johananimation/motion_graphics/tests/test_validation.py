from motion_graphics.schemas import Storyboard, Scene, VisualElement, Resolution
from motion_graphics.validator import validate_storyboard, load_storyboard_text, StoryboardValidationError


def _elem(**kw):
    base = dict(element_id="e1", type="section_title", template="section_title",
                content="T", start=0.5, duration=1.5, animation="fade_in",
                layout="center")
    base.update(kw)
    return VisualElement(**base)


def _sb(elements, video_duration=10.0, source_terms=None, scene_end=9.0):
    return Storyboard(
        video_duration=video_duration,
        source_terms=source_terms or [],
        scenes=[Scene(scene_id="s1", start=0, end=scene_end, visual_elements=elements)],
    )


def test_valid_plan_passes():
    r = validate_storyboard(_sb([_elem()]), strict=False)
    assert r.ok is True
    assert r.errors == []


def test_unknown_template_fails():
    r = validate_storyboard(_sb([_elem(template="nope")]), strict=False)
    assert r.ok is False
    assert any("template" in e for e in r.errors)


def test_unknown_animation_fails():
    r = validate_storyboard(_sb([_elem(animation="spin_360")]), strict=False)
    assert r.ok is False


def test_invalid_animation_for_template_fails():
    r = validate_storyboard(_sb([_elem(template="lower_third", animation="image_parallax")]), strict=False)
    assert r.ok is False


def test_exceeds_video_fails():
    # Element within its scene, but scene extends past the declared video.
    r = validate_storyboard(
        _sb([_elem(start=8.0, duration=3.0)], video_duration=10.0, scene_end=12.0),
        strict=False,
    )
    assert r.ok is False
    assert any("exceeds video duration" in e for e in r.errors)


def test_missing_content_fails():
    r = validate_storyboard(_sb([_elem(content=None)]), strict=False)
    assert r.ok is False
    assert any("content" in e for e in r.errors)


def test_grounding_fails_for_fabricated_fact():
    el = _elem(template="infographic", type="infographic", content=None,
               animation="counter_reveal", data={"bars": [{"label": "MadeUpFact", "value": 7}]})
    r = validate_storyboard(_sb([el], source_terms=["Knowledge", "Control"]), strict=False)
    assert r.ok is False
    assert any("not traceable" in e for e in r.errors)


def test_grounding_passes_when_grounded():
    el = _elem(template="timeline", type="timeline", animation="line_draw",
               data={"items": ["Heads", "Tails"]})
    r = validate_storyboard(_sb([el], source_terms=["Heads", "Tails"]), strict=False)
    assert r.ok is True


def test_strict_raises():
    import pytest
    with pytest.raises(StoryboardValidationError):
        validate_storyboard(_sb([_elem(template="nope")]), strict=True)


def test_load_valid_json_str():
    text = '{"schema_version":"1.0","video_duration":10,"scenes":[]}'
    sb = load_storyboard_text(text)
    assert sb.video_duration == 10.0


def test_load_invalid_json_fails():
    import pytest
    with pytest.raises(StoryboardValidationError):
        load_storyboard_text("{not json")
