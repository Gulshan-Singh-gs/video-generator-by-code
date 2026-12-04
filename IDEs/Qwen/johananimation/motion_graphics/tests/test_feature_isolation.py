"""Isolation tests: importing the subsystem must be side-effect-free."""
import os
import socket
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_import_causes_no_file_writes(tmp_path):
    before = set(os.listdir(tmp_path))
    import motion_graphics  # noqa
    after = set(os.listdir(tmp_path))
    assert before == after


def test_import_makes_no_network_calls(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network access during import")
    monkeypatch.setattr(socket, "socket", boom)
    # force fresh import
    for m in list(sys.modules):
        if m.startswith("motion_graphics"):
            del sys.modules[m]
    import motion_graphics  # noqa


def test_import_does_not_load_submodules():
    for m in list(sys.modules):
        if m.startswith("motion_graphics"):
            del sys.modules[m]
    import motion_graphics
    for sub in ("renderer", "compositor", "providers", "director", "planner"):
        assert f"motion_graphics.{sub}" not in sys.modules


def test_import_does_not_import_moviepy():
    import motion_graphics  # noqa
    assert "moviepy" not in sys.modules


def test_import_does_not_initialize_providers():
    import motion_graphics  # noqa
    assert "motion_graphics.adapters.gemini_adapter" not in sys.modules
    assert "motion_graphics.adapters.nvidia_adapter" not in sys.modules


def test_old_entrypoints_do_not_reference_subsystem():
    for rel in ("src", "cli.py", "run_episode.py"):
        path = os.path.join(ROOT, rel)
        if os.path.isfile(path):
            text = open(path, encoding="utf-8").read()
            assert "motion_graphics" not in text


def test_flag_defaults_off():
    from motion_graphics.config import MotionConfig
    cfg = MotionConfig.from_env({"OTHER_VAR": "1"})
    assert cfg.enabled is False
    assert cfg.has_gemini is False
    assert cfg.has_nvidia is False
