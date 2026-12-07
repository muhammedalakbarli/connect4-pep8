"""Tests for the rules of the game."""

import pytest

from connectfour.rules import COLS, EMPTY, PLAYER_ONE, PLAYER_TWO, ROWS, Game

DRAW = [0, 1, 0, 1, 0, 1, 1, 0, 1, 0, 1, 0, 2, 3, 2, 3, 2, 3, 3, 2, 3, 2,
        3, 2, 4, 5, 4, 5, 4, 5, 5, 4, 5, 4, 5, 4, 6, 6, 6, 6, 6, 6]


def play(moves, first=PLAYER_ONE):
    """Return a game after the given columns have been played."""
    game = Game(first)
    for col in moves:
        game.play(col)
    return game


@pytest.mark.parametrize("moves, direction", [
    ([0, 6, 1, 6, 2, 6, 3], "horizontal"),
    ([2, 3, 2, 3, 2, 3, 2], "vertical"),
    ([0, 1, 1, 2, 2, 3, 2, 3, 3, 6, 3], "diagonal"),
    ([6, 5, 5, 4, 4, 3, 4, 3, 3, 0, 3], "diagonal"),
])
def test_win(moves, direction):
    """Every direction is recognised, and only on the last move."""
    assert not play(moves[:-1]).over
    game = play(moves)
    assert game.winner == PLAYER_ONE
    assert len(game.win_cells) == 4
    assert game.line_direction() == direction


def test_line_longer_than_four_is_returned_whole():
    """Filling the gap in a row of seven highlights all the discs."""
    game = play([0, 0, 1, 1, 2, 2, 4, 4, 5, 5, 6, 6, 3])
    assert game.winner == PLAYER_ONE
    assert len(game.win_cells) == 7


def test_draw():
    """A full board without a line is a draw."""
    game = play(DRAW)
    assert game.draw and game.over
    assert game.winner == EMPTY
    assert game.legal_moves() == []


def test_full_column_and_bad_columns_are_rejected():
    """Illegal moves raise and leave the game unchanged."""
    game = play([0] * ROWS)
    for col in (0, -1, COLS):
        assert not game.can_play(col)
        with pytest.raises(ValueError):
            game.play(col)
    assert game.move_count == ROWS


def test_no_moves_after_the_game_is_over():
    """A finished game does not accept more discs."""
    game = play([0, 6, 1, 6, 2, 6, 3])
    with pytest.raises(ValueError):
        game.play(4)


def test_undo_restores_every_position():
    """Undoing a whole game walks back through the same positions."""
    game = Game(PLAYER_TWO)
    seen = []
    for col in [2, 3, 2, 3, 2, 3, 2]:
        seen.append(([row[:] for row in game.grid], game.current))
        game.play(col)
    assert game.winner == PLAYER_TWO
    while game.history:
        game.undo()
        assert (game.grid, game.current) == seen.pop()
        assert not game.over
    with pytest.raises(ValueError):
        game.undo()


def test_copy_is_independent():
    """Playing on a copy does not touch the original."""
    game = play([3, 3])
    clone = game.copy()
    clone.play(3)
    assert game.history == [3, 3]
    assert clone.last_move() == (ROWS - 3, 3)
