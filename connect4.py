"""Connect 4 for two players in the terminal.

Players take turns dropping pieces into a 6 x 7 grid. The first player
to line up four pieces horizontally, vertically or diagonally wins. If
the grid fills up first, the game is a tie.

Run with:  python connect4.py
"""

from itertools import cycle

ROWS = 6
COLUMNS = 7
WIN_LENGTH = 4
EMPTY = " "
PLAYER_PIECES = ("X", "O")

# Every line is checked from its first cell, so four directions cover
# all horizontal, vertical and diagonal lines on the board.
DIRECTIONS = (
    (0, 1),   # Horizontal, to the right.
    (1, 0),   # Vertical, downwards.
    (1, 1),   # Diagonal, down and to the right.
    (-1, 1),  # Diagonal, up and to the right.
)

BORDER_LINE = "+---" * COLUMNS + "+"
COLUMN_LABELS = "  " + "   ".join(str(n) for n in range(1, COLUMNS + 1))

Board = list[list[str]]
Cell = tuple[int, int]
Direction = tuple[int, int]


def create_board() -> Board:
    """Return an empty board with ROWS rows and COLUMNS columns."""
    return [[EMPTY for _ in range(COLUMNS)] for _ in range(ROWS)]


def print_board(board: Board) -> None:
    """Print the board with the column numbers above it."""
    print("\n" + COLUMN_LABELS)
    print(BORDER_LINE)
    for row in board:
        print("| " + " | ".join(row) + " |")
        print(BORDER_LINE)


def is_valid_move(board: Board, column: int) -> bool:
    """Return True if the column exists and still has an empty cell."""
    # Row 0 is the top row, so a full column has its top cell taken.
    return 0 <= column < COLUMNS and board[0][column] == EMPTY


def drop_piece(board: Board, column: int, piece: str) -> bool:
    """Place a piece in the lowest empty row of the column.

    Return True if the piece was placed, or False if the column is full.
    """
    # Search from the bottom row up, because pieces fall down.
    for row in range(ROWS - 1, -1, -1):
        if board[row][column] == EMPTY:
            board[row][column] = piece
            return True
    return False


def is_on_board(row: int, column: int) -> bool:
    """Return True if the cell lies inside the board."""
    return 0 <= row < ROWS and 0 <= column < COLUMNS


def has_line_from(board: Board, piece: str, start: Cell,
                  direction: Direction) -> bool:
    """Return True if WIN_LENGTH pieces line up from the start cell."""
    start_row, start_column = start
    row_step, column_step = direction
    for step in range(WIN_LENGTH):
        row = start_row + step * row_step
        column = start_column + step * column_step
        if not is_on_board(row, column) or board[row][column] != piece:
            return False
    return True


def check_winner(board: Board, piece: str) -> bool:
    """Return True if the piece has WIN_LENGTH in a row anywhere."""
    return any(
        has_line_from(board, piece, (row, column), direction)
        for row in range(ROWS)
        for column in range(COLUMNS)
        for direction in DIRECTIONS
    )


def is_board_full(board: Board) -> bool:
    """Return True if no column has room for another piece."""
    # Pieces stack from the bottom, so only the top row needs checking.
    return all(cell != EMPTY for cell in board[0])


def get_player_move(board: Board, player_number: int, piece: str) -> int:
    """Ask the player for a column until they choose a valid one.

    Return the chosen column as a zero-based index.
    """
    prompt = (f"\nPlayer {player_number} ({piece}), "
              f"choose a column (1-{COLUMNS}): ")
    while True:
        try:
            # Players count columns from 1; the list counts from 0.
            column = int(input(prompt)) - 1
        except ValueError:
            print("Invalid input! Please enter a number between 1 and "
                  f"{COLUMNS}.")
            continue
        if is_valid_move(board, column):
            return column
        print("That column is either full or out of bounds. Try another!")


def play_game() -> None:
    """Play one game until a player wins or the board is full."""
    board = create_board()
    print("=== Welcome to Connect 4! ===")
    print_board(board)

    for player_number, piece in cycle(enumerate(PLAYER_PIECES, start=1)):
        column = get_player_move(board, player_number, piece)
        drop_piece(board, column, piece)
        print_board(board)

        if check_winner(board, piece):
            print(f"\n Congratulations! Player {player_number} ({piece}) "
                  "wins! 🎉")
            return
        if is_board_full(board):
            print("\nIt's a tie! The board is completely full.")
            return


def main() -> None:
    """Start the game and end it quietly if the input is closed."""
    try:
        play_game()
    except (EOFError, KeyboardInterrupt):
        # Ctrl+D or Ctrl+C should end the game, not show a traceback.
        print("\nGame ended.")


if __name__ == "__main__":
    main()
