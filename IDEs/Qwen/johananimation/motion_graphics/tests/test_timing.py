from motion_graphics.schemas import (
    seconds_to_frames,
    frames_to_seconds,
    round_to_frame_seconds,
)


def test_seconds_to_frames():
    assert seconds_to_frames(2.0, 30) == 60
    assert seconds_to_frames(1.0, 25) == 25


def test_frames_to_seconds():
    assert frames_to_seconds(30, 30) == 1.0


def test_round_to_frame():
    # 0.033*30 = 0.99 -> rounds to 1 frame -> 1/30 s
    assert round_to_frame_seconds(0.033, 30) == 1 / 30


def test_round_inverse():
    assert abs(round_to_frame_seconds(3.5, 30) - 3.5) <= (1 / 30)
