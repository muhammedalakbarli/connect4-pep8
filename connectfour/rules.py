"""The rules of Connect Four, independent of graphics and AI.

Rows are counted from the top (row 0 is the top row), the same way the
board is drawn on screen.
"""

ROWS = 6
COLS = 7
EMPTY = 0
PLAYER_ONE = 1
PLAYER_TWO = 2

DIRECTIONS = ((0, 1), (1, 0), (1, 1), (-1, 1))


def other(player):
    """Return the opponent of a player."""
    return PLAYER_TWO if player == PLAYER_ONE else PLAYER_ONE


class Game:
    """A game in progress: the grid, whose turn it is and the result."""

    def __init__(self, first=PLAYER_ONE):
        """Start an empty game; ``first`` makes the first move."""
        self.grid = [[EMPTY] * COLS for _ in range(ROWS)]
        self.first = first
        self.current = first
        self.history = []          # columns, in the order they were played
        self.winner = EMPTY
        self.win_cells = []
        self.draw = False

    # ---------------------------------------------------------- queries

    @property
    def over(self):
        """True once somebody has won or the board is full."""
        return self.winner != EMPTY or self.draw

    @property
    def move_count(self):
        """Number of discs on the board."""
        return len(self.history)

    def can_play(self, col):
        """True if a disc can be dropped into column ``col``."""
        return (not self.over and 0 <= col < COLS
                and self.grid[0][col] == EMPTY)

    def landing_row(self, col):
        """Row a disc dropped in ``col`` would land in, or None if full."""
        for row in range(ROWS - 1, -1, -1):
            if self.grid[row][col] == EMPTY:
                return row
        return None

    def legal_moves(self):
        """Columns that still have room."""
        return [c for c in range(COLS) if self.can_play(c)]

    def column_height(self, col):
        """Number of discs in a column."""
        return sum(1 for row in range(ROWS) if self.grid[row][col] != EMPTY)

    def last_move(self):
        """(row, col) of the most recent disc, or None."""
        if not self.history:
            return None
        col = self.history[-1]
        row = ROWS - self.column_height(col)
        return row, col

    # --------------------------------------------------------- changes

    def play(self, col):
        """Drop the current player's disc into ``col``; return its row."""
        if not self.can_play(col):
            raise ValueError(f"column {col} is not playable")
        row = self.landing_row(col)
        player = self.current
        self.grid[row][col] = player
        self.history.append(col)
        cells = self._line_through(row, col, player)
        if cells:
            self.winner = player
            self.win_cells = cells
        elif len(self.history) == ROWS * COLS:
            self.draw = True
        else:
            self.current = other(player)
        return row

    def undo(self):
        """Take back the last move; return its (row, col)."""
        if not self.history:
            raise ValueError("nothing to undo")
        col = self.history.pop()
        row = ROWS - self.column_height(col)
        player = self.grid[row][col]
        self.grid[row][col] = EMPTY
        self.winner = EMPTY
        self.win_cells = []
        self.draw = False
        self.current = player
        return row, col

    def copy(self):
        """Return an independent copy of the game."""
        clone = Game(self.first)
        for col in self.history:
            clone.play(col)
        return clone

    # --------------------------------------------------------- helpers

    def _line_through(self, row, col, player):
        """Return the winning cells through (row, col), or [].

        A line longer than four (for example five in a row) is returned
        whole, so it can be highlighted completely.
        """
        for d_row, d_col in DIRECTIONS:
            cells = [(row, col)]
            for sign in (1, -1):
                r, c = row + sign * d_row, col + sign * d_col
                while (0 <= r < ROWS and 0 <= c < COLS
                       and self.grid[r][c] == player):
                    cells.append((r, c))
                    r, c = r + sign * d_row, c + sign * d_col
            if len(cells) >= 4:
                return sorted(cells, key=lambda cell: (cell[1], -cell[0]))
        return []

    def line_direction(self):
        """Name of the winning line's direction, or None."""
        if len(self.win_cells) < 2:
            return None
        (r0, c0), (r1, c1) = self.win_cells[0], self.win_cells[1]
        if r0 == r1:
            return "horizontal"
        if c0 == c1:
            return "vertical"
        return "diagonal"
