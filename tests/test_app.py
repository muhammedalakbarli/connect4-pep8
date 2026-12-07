"""Play the real game without a window."""

import json

import pygame
import pytest

from connectfour.app import GameScene, MenuScene, resource
from connectfour.rules import PLAYER_ONE, PLAYER_TWO


def press(app, key):
    """Send one key press."""
    app.handle(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0))


def run(app, seconds):
    """Advance the game by simulated time."""
    for _ in range(round(seconds * 60)):
        app.frame(1 / 60)


def wait_for_turn(app):
    """Run until a human may move or the round is over."""
    for _ in range(2000):
        if app.scene.state in ("turn", "over"):
            return
        app.frame(1 / 60)
        pygame.time.wait(1)         # let the engine thread work
    raise AssertionError("the turn never came")


def play(app, columns):
    """Drop discs with the number keys."""
    for col in columns:
        wait_for_turn(app)
        press(app, pygame.K_1 + col)
    wait_for_turn(app)


def test_every_sound_in_the_manifest_exists():
    """No effect points to a missing file."""
    manifest = json.loads(resource("sfx", "manifest.json").read_text())
    for files in manifest.values():
        for name in files:
            assert resource("sfx", name).is_file()


def test_two_player_round(app):
    """Menu, a won round, the result card, the next round and back."""
    assert isinstance(app.scene, MenuScene)
    press(app, pygame.K_DOWN)
    press(app, pygame.K_RETURN)
    scene = app.scene
    assert isinstance(scene, GameScene) and scene.level is None

    play(app, [0, 6, 1, 6, 2, 6, 3])
    assert scene.game.winner == PLAYER_ONE
    assert scene.score == {PLAYER_ONE: 1, PLAYER_TWO: 0}
    run(app, 2.5)
    press(app, pygame.K_RETURN)
    assert scene.game.history == []
    assert scene.game.current == PLAYER_TWO

    press(app, pygame.K_ESCAPE)
    run(app, 0.1)
    assert scene.paused
    scene.leave()
    assert isinstance(app.scene, MenuScene)


def test_undo_against_the_computer(app):
    """Undo takes back the computer's reply and the player's move."""
    app.start_game("easy")
    play(app, [3])
    assert len(app.scene.game.history) == 2
    press(app, pygame.K_u)
    assert app.scene.game.history == []
    assert app.scene.state == "turn"


@pytest.mark.parametrize("level", ["easy", "medium", "hard"])
def test_result_is_saved(app, level):
    """A finished game against the computer is written to disk."""
    app.start_game(level)
    while app.scene.state != "over":
        play(app, [app.scene.game.legal_moves()[0]])
    saved = json.loads(app.stats.path.read_text())
    assert sum(saved[level].values()) == 1


def test_clock_stops_when_paused_and_when_over(app):
    """Only playing time is counted."""
    app.start_game(None)
    run(app, 1)
    press(app, pygame.K_ESCAPE)
    run(app, 3)
    assert app.scene.elapsed == pytest.approx(1, abs=0.05)
    press(app, pygame.K_ESCAPE)
    play(app, [0, 6, 1, 6, 2, 6, 3])
    at_end = app.scene.elapsed
    run(app, 3)
    assert app.scene.elapsed == at_end


def test_hint(app):
    """The hint points at the winning column."""
    app.start_game(None)
    play(app, [0, 6, 1, 6, 2, 6])
    press(app, pygame.K_h)
    thread = app.scene.hint_thread
    if thread is not None:
        thread.join(10)
    assert app.scene.hint_col == 3


def test_late_hint_is_dropped(app):
    """A hint for the previous round never shows up in the next one."""
    app.start_game(None)
    play(app, [3])
    press(app, pygame.K_h)
    thread = app.scene.hint_thread
    app.scene.restart()
    if thread is not None:
        thread.join(10)
    assert app.scene.hint_col is None
