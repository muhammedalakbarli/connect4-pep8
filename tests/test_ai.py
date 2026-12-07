"""Tests for the engine, checked against the plain rules."""

import random

import pytest

from connectfour import ai
from connectfour.rules import Game

LEVELS = list(ai.LEVELS)


def random_game(rng, length):
    """Return an unfinished random game with ``length`` discs."""
    while True:
        game = Game()
        while not game.over and game.move_count < length:
            game.play(rng.choice(game.legal_moves()))
        if not game.over:
            return game


def solve(game, cache):
    """Result for the side to move with perfect play: 1, 0 or -1."""
    key = tuple(map(tuple, game.grid))
    if key not in cache:
        cache[key] = max(value_of(game, c, cache)
                         for c in game.legal_moves())
    return cache[key]


def value_of(game, col, cache):
    """Result for the side to move after it plays ``col``."""
    game.play(col)
    if game.winner:
        value = 1
    elif game.draw:
        value = 0
    else:
        value = -solve(game, cache)
    game.undo()
    return value


@pytest.mark.parametrize("level", LEVELS)
def test_takes_a_win(level):
    """Every level finishes the game when it can."""
    for _ in range(20):
        result = ai.Engine().search([0, 6, 1, 6, 2, 6], level)
        assert result.col == 3
        assert result.moves_to_win(6) == 1


@pytest.mark.parametrize("level", ["hard", "master"])
def test_blocks_a_threat(level):
    """The strong levels never overlook an open three."""
    assert ai.Engine().search([3, 0, 3, 0, 3], level).col == 3


def test_bitboards_agree_with_the_rules():
    """alignment() and winning_cells() match the grid-based rules."""
    rng = random.Random(1)
    for _ in range(300):
        game = Game()
        while not game.over:
            cur, mask, _ = ai._position(game.history)
            wins = ai.winning_cells(cur, mask)
            playable = (mask + ai.BOTTOM) & ai.BOARD
            for col in game.legal_moves():
                expected = bool(wins & playable & ai.COL_MASK[col])
                game.play(col)
                assert bool(game.winner) == expected
                game.undo()
            game.play(rng.choice(game.legal_moves()))
        cur, mask, _ = ai._position(game.history)
        assert ai.alignment(cur ^ mask) == bool(game.winner)


def test_endgames_match_a_brute_force_solver():
    """In endgames the engine finds the true result and keeps it."""
    rng = random.Random(2)
    results = set()
    for _ in range(60):
        game = random_game(rng, 31)
        cache = {}
        truth = solve(game, cache)
        found = ai.Engine().search(game.history, "master")
        assert (found.score > 0) - (found.score < 0) == truth
        assert value_of(game, found.col, cache) == truth
        results.add(truth)
    assert results == {-1, 0, 1}


def test_cancelled_search_stops():
    """A cancel request is honoured, even if it comes very early."""
    engine = ai.Engine()
    engine.cancelled = True
    with pytest.raises(ai.Timeout):
        engine.search([], "master")


def test_full_board_is_an_error():
    """There is no move to choose on a full board."""
    with pytest.raises(ValueError):
        ai.Engine().search([c for c in range(7) for _ in range(6)])
