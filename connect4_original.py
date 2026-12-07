ROWS = 6
COLS = 7

def create_board():
    """Creates an empty 6x7 Connect 4 board."""
    return [[' ' for _ in range(COLS)] for _ in range(ROWS)]

def print_board(board):
    """Prints the board with column numbers at the top."""
    print("\n  1   2   3   4   5   6   7")
    print("+---" * COLS + "+")
    for row in board:
        print("| " + " | ".join(row) + " |")
        print("+---" * COLS + "+")

def is_valid_column(board, col):
    """Checks if a column is within bounds and not full."""
    return 0 <= col < COLS and board[0][col] == ' '

def drop_piece(board, col, piece):
    """Drops a piece to the lowest available row in the chosen column."""
    for row in range(ROWS - 1, -1, -1):
        if board[row][col] == ' ':
            board[row][col] = piece
            return row
    return -1

def check_win(board, piece):
    """Checks horizontal, vertical, and both diagonal directions for 4 in a row."""
    # 1. Check horizontal locations
    for r in range(ROWS):
        for c in range(COLS - 3):
            if all(board[r][c + i] == piece for i in range(4)):
                return True

    # 2. Check vertical locations
    for r in range(ROWS - 3):
        for c in range(COLS):
            if all(board[r + i][c] == piece for i in range(4)):
                return True

    # 3. Check positively sloped diagonals (\)
    for r in range(ROWS - 3):
        for c in range(COLS - 3):
            if all(board[r + i][c + i] == piece for i in range(4)):
                return True

    # 4. Check negatively sloped diagonals (/)
    for r in range(3, ROWS):
        for c in range(COLS - 3):
            if all(board[r - i][c + i] == piece for i in range(4)):
                return True

    return False

def is_board_full(board):
    """Checks if the top row has no empty spaces left."""
    return all(board[0][c] != ' ' for c in range(COLS))

def play_game():
    """Main game loop."""
    board = create_board()
    players = ['X', 'O']
    turn = 0

    print("=== Welcome to Connect 4! ===")
    print_board(board)

    while True:
        current_piece = players[turn % 2]
        
        try:
            choice = int(input(f"\nPlayer {turn % 2 + 1} ({current_piece}), choose a column (1-7): ")) - 1
        except ValueError:
            print("Invalid input! Please enter a number between 1 and 7.")
            continue

        if not is_valid_column(board, choice):
            print("That column is either full or out of bounds. Try another!")
            continue

        # Place piece and display updated board
        drop_piece(board, choice, current_piece)
        print_board(board)

        # Check for win or tie
        if check_win(board, current_piece):
            print(f"\n Congratulations! Player {turn % 2 + 1} ({current_piece}) wins! 🎉")
            break

        if is_board_full(board):
            print("\nIt's a tie! The board is completely full.")
            break

        turn += 1

if __name__ == "__main__":
    play_game()