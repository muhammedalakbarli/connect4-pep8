# Connect 4: PEP 8 refactor

[![CI](https://github.com/muhammedalakbarli/connect4-pep8/actions/workflows/ci.yml/badge.svg)](https://github.com/muhammedalakbarli/connect4-pep8/actions/workflows/ci.yml)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
[![Code: MIT](https://img.shields.io/badge/code-MIT-green)](LICENSE)

**English** · [Azərbaycanca](README.az.md)

A two-player Connect 4 game for the terminal, in two versions: the original
code and the same game refactored to follow PEP 8. Both play the same way; the
difference is how the code reads.

The repository also has a third version: a [desktop game](#desktop-game) with
graphics, sound and a computer opponent.

| Version | What it is | Code |
|---|---|---|
| 0.1 | Original terminal game | [`connect4_original.py`](connect4_original.py) |
| 0.2 | The same game, refactored to PEP 8 | [`connect4.py`](connect4.py) |
| 1.0 | Desktop game | [`connectfour/`](connectfour/) |

## Terminal game

### How to run

You need Python 3.9 or newer. There is nothing to install.

```bash
git clone https://github.com/muhammedalakbarli/connect4-pep8.git
cd connect4-pep8
python connect4.py
```

To run the original version, use `python connect4_original.py`.

### How to play

Players X and O take turns choosing a column from 1 to 7. The piece falls to the
lowest free row. The first player with four pieces in a row (horizontal,
vertical or diagonal) wins. If the board fills up first, the game is a tie.

### What the refactor changed

| | Original | Refactored |
|---|---|---|
| flake8 issues | 13 ([`lint_before.txt`](lint_before.txt)) | 0 ([`lint_after.txt`](lint_after.txt) is empty) |
| Win check | Four separate loops | One helper and a table of directions |
| Board size, pieces, win length | Partly written as 4, 7, `' '`, `'X'` in the code | Named constants |
| Input | Inside the game loop | `get_player_move()` |
| Type hints | None | Every function |
| Ctrl+C or Ctrl+D | Traceback | Ends the game cleanly |

[`REFLECTION.md`](REFLECTION.md) explains the reasons. To check the style
yourself:

```bash
pip install flake8
flake8 connect4_original.py
flake8 connect4.py
```

## Desktop game

Play against a bitboard engine with four difficulty levels, or against a friend
on the same computer. The interface is in Azerbaijani.

![A game against the computer, ending with a diagonal win](docs/gameplay.gif)

### How to run

You need Python 3.10 or newer. In the cloned folder:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e .
connectfour
```

On Linux, `./play.sh` does this in one step, and
`./packaging/install-desktop.sh` adds the game to the application menu.

### Controls

| Key | Action |
|---|---|
| Mouse, or `1`–`7` | Drop a disc into a column |
| `←` `→`, then `Enter` | Choose a column and drop |
| `U` or `Ctrl+Z` | Undo (against the computer: its reply and your move) |
| `H` | Hint: the engine shows a good move |
| `Esc` | Pause |
| `M` | Sound on or off |
| `F11` / `F12` | Full screen / save a screenshot to `~/Pictures` |

### Features

<p>
  <img src="docs/menu.jpg" width="49%" alt="Main menu">
  <img src="docs/levels.jpg" width="49%" alt="Difficulty levels">
  <img src="docs/game.jpg" width="49%" alt="The computer is thinking">
  <img src="docs/result.jpg" width="49%" alt="Result card">
</p>

**Engine** ([`ai.py`](connectfour/ai.py))

- Bitboards, negamax with alpha-beta pruning, a transposition table and move
  ordering by threats.
- Positions it cannot search to the end are scored by open threats, including
  the odd/even row rule that decides many endgames.
- While it thinks, its disc hovers over the column it is searching. When it
  finds a forced win, it tells you how many moves are left.

| Level | Search |
|---|---|
| Asan (easy) | 2 plies, 30% random moves |
| Orta (medium) | 4 plies, 10% random moves |
| Çətin (hard) | 9 plies |
| Usta (master) | Deepens for 1.6 seconds: 11–12 plies in the opening, more later |

**Graphics** ([`gfx.py`](connectfour/gfx.py))

- The board and discs are drawn at start-up with numpy and signed distance
  fields. The game loads no image files.
- Discs fall behind the board with gravity and a bounce.

**Sound** ([`audio.py`](connectfour/audio.py))

- Recorded sounds with several variations; the same one never plays twice in a
  row.
- A disc is heard from the side it lands on, and louder when it falls further.
- The music fades between menu and game, and gets quieter under the win jingle
  or when the window is in the background.

## Project layout

```
connect4_original.py   original terminal game, unchanged
connect4.py            PEP 8 refactor of the terminal game
lint_before.txt        flake8 output for the original
lint_after.txt         flake8 output for the refactor (empty)
REFLECTION.md          what changed and why
connectfour/           desktop game
  rules.py             rules, undo, win detection (no graphics)
  ai.py                engine
  gfx.py               sprites
  audio.py             sound system
  app.py               window, menus, animation, input
  assets/              sounds, music, fonts and their credits
tests/                 test suite for all three versions
tools/                 script that builds the sound files from their sources
packaging/             icon and Linux menu entry
docs/                  pictures for this page
```

## Development

```bash
pip install -e ".[dev]"
pytest
flake8 connect4.py connectfour tests tools
```

The tests run without a screen or a sound card. Among other things they confirm
that both terminal versions print the same output for the same input, check the
engine against a brute-force solver in endgames, and play whole games through
the real interface. [`CHANGELOG.md`](CHANGELOG.md) lists the versions by date.

## Licence and credits

The code is under the [MIT licence](LICENSE). The assets have their own
licences, listed in [`CREDITS.md`](connectfour/assets/CREDITS.md):

- Music: "Lobby Time" and "Airport Lounge" by Kevin MacLeod
  ([incompetech.com](https://incompetech.com)),
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- Sound effects: [Kenney](https://kenney.nl), CC0
- Font: [Inter](https://rsms.me/inter), SIL Open Font License 1.1

Connect Four is a trademark of Hasbro. This is a non-commercial student project
and is not connected with Hasbro.
