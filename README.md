# Connect 4: PEP 8 refactor

A two-player Connect 4 game for the terminal, in two versions: the original
code and the same game refactored to follow PEP 8. Both versions play the same
way; the difference is how the code reads.

## How to play

Players X and O take turns choosing a column from 1 to 7. The piece falls to the
lowest free row. The first player with four pieces in a row (horizontal,
vertical or diagonal) wins. If the board fills up first, the game is a tie.

## How to run

You need Python 3.9 or newer. There is nothing to install.

```bash
git clone https://github.com/muhammedalakbarli/connect4-pep8.git
cd connect4-pep8
python connect4.py
```

To run the original version, use `python connect4_original.py`.

## Files

| File | What it contains |
|---|---|
| `connect4_original.py` | The original code, unchanged |
| `connect4.py` | The refactored code |
| `lint_before.txt` | flake8 output for the original: 13 issues |
| `lint_after.txt` | flake8 output for the refactored version: empty, 0 issues |
| `REFLECTION.md` | What changed and why |

## Check the style

```bash
pip install flake8
flake8 connect4_original.py
flake8 connect4.py
```
