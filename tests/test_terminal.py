"""The two terminal versions must behave exactly the same."""

import os
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
JUNK = ["", "a", "0", "8", "-1", "99", "3.5", " 4 ", "x7"]
DRAW = ("1 2 1 2 1 2 2 1 2 1 2 1 3 4 3 4 3 4 4 3 4 3 4 3 "
        "5 6 5 6 5 6 6 5 6 5 6 5 7 7 7 7 7 7")


def run(script, lines):
    """Feed the lines to one version; return its output and exit code."""
    result = subprocess.run(
        [sys.executable, str(ROOT / script)],
        input="\n".join(lines) + "\n", capture_output=True, timeout=30,
        encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"})
    return result.stdout, result.returncode


@pytest.mark.parametrize("moves, ending", [
    ("1 7 2 7 3 7 4", "Player 1 (X) wins!"),
    ("3 4 3 4 3 4 3", "Player 1 (X) wins!"),
    ("1 2 2 3 3 4 3 4 4 7 4", "Player 1 (X) wins!"),
    ("7 1 1 2 2 3 7 4", "Player 2 (O) wins!"),
    (DRAW, "It's a tie!"),
])
def test_same_game(moves, ending):
    """Wins and a draw print the same text in both versions."""
    old = run("connect4_original.py", moves.split())
    assert ending in old[0]
    assert run("connect4.py", moves.split()) == old


@pytest.mark.parametrize("seed", range(20))
def test_same_output_for_random_input(seed):
    """Random games with invalid input in between also match."""
    rng = random.Random(seed)
    lines = [rng.choice(JUNK) if rng.random() < 0.15
             else str(rng.randint(1, 7)) for _ in range(600)]
    old = run("connect4_original.py", lines)
    assert old[1] == 0
    assert run("connect4.py", lines) == old


def test_closed_input():
    """The refactored version ends cleanly when the input is closed."""
    output, code = run("connect4.py", ["1"])
    assert code == 0
    assert output.endswith("Game ended.\n")
