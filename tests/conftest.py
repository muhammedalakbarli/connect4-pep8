"""Shared fixtures: run the game without a screen or a sound card."""

import os

import pytest

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"


@pytest.fixture
def app(tmp_path, monkeypatch):
    """A headless game whose statistics go to a temporary folder."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    from connectfour.app import App
    return App(headless=True)
