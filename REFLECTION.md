# Reflection: Connect 4 refactor

## Linter results

flake8 reported **13 issues** in `connect4_original.py` and **0** in
`connect4.py`. The most common was **E302** (two blank lines expected
before a function): 7 of the 13. The rest were three E501 long lines,
one whitespace-only line (W293), E305 and a missing final newline (W292).

## My three most important changes

1. **One win-check helper instead of four copied loops.**
   `has_line_from()` walks `WIN_LENGTH` cells in one
   `(row_step, column_step)` direction, and `check_winner()` tries the
   four `DIRECTIONS`. A reader now has to understand one loop, not four
   nearly identical ones.
2. **Named constants instead of magic values.** `ROWS`, `COLUMNS`,
   `WIN_LENGTH`, `EMPTY` and `PLAYER_PIECES` replace 6, 7, 4, `' '`,
   `'X'` and `'O'`. The column labels and messages are built from
   `COLUMNS`; in the original, changing `COLS` still left the header
   and two messages saying "1-7".
3. **Small single-purpose functions.** Reading and validating input moved
   into `get_player_move()`, the turn loop into `play_game()`, and
   start-up into `main()` behind the `__main__` guard. Every function has
   a docstring and type hints.

## Hardest rule

The 79-character limit (72 for comments). The prompt and win message
were longer, and I had to split them inside brackets without changing
the printed text.

## Adding "play again"

`play_game()` creates a fresh board and returns when a game ends, with no
global state. A "play again" feature only needs a loop in `main()` that
calls `play_game()` and asks whether to continue.

## Testing

I tested a horizontal, vertical and diagonal win, a draw, and bad input
(letters, an empty line, 0, 8, a full column). In 300 random games the
output matched the original exactly. Ctrl+D and Ctrl+C now end the game
cleanly instead of crashing.

## AI use

I used an AI coding assistant (Claude) in this task. It explained the
flake8 messages, suggested the new structure and ran the comparison tests.
