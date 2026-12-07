"""Connect Four engine: bitboards, negamax, alpha-beta and a hash table.

Board layout (Pascal Pons style): each column uses 7 bits, the bottom
cell is the lowest bit, the 7th bit is an always-empty sentinel that
stops lines from wrapping into the next column.
"""

import random
import time

H = 6
W = 7
H1 = H + 1
BOTTOM = sum(1 << (c * H1) for c in range(W))
BOARD = BOTTOM * ((1 << H) - 1)
COL_MASK = [((1 << H) - 1) << (c * H1) for c in range(W)]
TOP_MASK = [1 << (H - 1 + c * H1) for c in range(W)]
ORDER = (3, 2, 4, 1, 5, 0, 6)
CENTER = COL_MASK[3]
NEAR = COL_MASK[2] | COL_MASK[4]
FAR = COL_MASK[1] | COL_MASK[5]
ODD_ROWS = sum(1 << (c * H1 + r) for c in range(W) for r in (0, 2, 4))
EVEN_ROWS = sum(1 << (c * H1 + r) for c in range(W) for r in (1, 3, 5))
WIN = 1000
INF = 10 ** 6

# name: (search depth, chance of a random move, time limit in seconds)
LEVELS = {
    "easy": (2, 0.30, None),
    "medium": (4, 0.10, None),
    "hard": (9, 0.0, None),
    "master": (42, 0.0, 1.6),
}


class Timeout(Exception):
    """Raised inside the search when time is up or it was cancelled."""


def alignment(pos):
    """True if the bitboard contains four in a row."""
    m = pos & (pos >> H1)
    if m & (m >> 2 * H1):
        return True
    m = pos & (pos >> H)
    if m & (m >> 2 * H):
        return True
    m = pos & (pos >> (H + 2))
    if m & (m >> 2 * (H + 2)):
        return True
    m = pos & (pos >> 1)
    return bool(m & (m >> 2))


def winning_cells(pos, mask):
    """Empty cells where ``pos`` would complete four in a row."""
    r = (pos << 1) & (pos << 2) & (pos << 3)
    for s in (H1, H, H + 2):
        p = (pos << s) & (pos << 2 * s)
        r |= p & (pos << 3 * s)
        r |= p & (pos >> s)
        p = (pos >> s) & (pos >> 2 * s)
        r |= p & (pos << s)
        r |= p & (pos >> 3 * s)
    return r & (BOARD ^ mask)


def _position(history):
    """Bitboards (stones of the player to move, all stones, move count)."""
    cur = mask = 0
    for col in history:
        cur ^= mask
        mask |= mask + (1 << (col * H1))
    return cur, mask, len(history)


class SearchResult:
    """What the engine found: the move and some details about it."""

    def __init__(self, col, score, depth, nodes):
        """Store the chosen column, its score and search statistics."""
        self.col = col
        self.score = score
        self.depth = depth
        self.nodes = nodes

    def moves_to_win(self, move_count):
        """Own moves until a forced win, or None if none was found."""
        if self.score < WIN - 50:
            return None
        plies = (WIN - self.score) - move_count
        return (plies + 1) // 2


class Engine:
    """A game-tree search over bitboards."""

    def __init__(self):
        """Create an engine with an empty transposition table."""
        self.tt = {}
        self.nodes = 0
        self.deadline = None
        self.cancelled = False
        self.current_col = None   # column being examined (for the UI)

    # -------------------------------------------------------- evaluation

    @staticmethod
    def evaluate(cur, mask, moves):
        """Heuristic score of a quiet position for the side to move."""
        opp = cur ^ mask
        t_cur = winning_cells(cur, mask)
        t_opp = winning_cells(opp, mask)
        score = 9 * (t_cur.bit_count() - t_opp.bit_count())
        # Threat parity (zugzwang): the first player profits from threats
        # on odd rows, the second player from threats on even rows.
        if moves % 2 == 0:
            score += 5 * ((t_cur & ODD_ROWS).bit_count()
                          - (t_opp & EVEN_ROWS).bit_count())
        else:
            score += 5 * ((t_cur & EVEN_ROWS).bit_count()
                          - (t_opp & ODD_ROWS).bit_count())
        score += 3 * ((cur & CENTER).bit_count() - (opp & CENTER).bit_count())
        score += 2 * ((cur & NEAR).bit_count() - (opp & NEAR).bit_count())
        score += (cur & FAR).bit_count() - (opp & FAR).bit_count()
        return max(-400, min(400, score))

    # ------------------------------------------------------------ search

    def negamax(self, cur, mask, moves, depth, alpha, beta):
        """Score of the position for the side to move."""
        self.nodes += 1
        if self.nodes & 2047 == 0:
            if self.cancelled or (self.deadline
                                  and time.perf_counter() > self.deadline):
                raise Timeout
        if moves == H * W:
            return 0
        possible = (mask + BOTTOM) & BOARD
        if winning_cells(cur, mask) & possible:
            return WIN - (moves + 1)
        opp = cur ^ mask
        opp_win = winning_cells(opp, mask)
        forced = possible & opp_win
        if forced:
            if forced & (forced - 1):
                return -(WIN - (moves + 2))
            possible = forced
        safe = possible & ~(opp_win >> 1)
        if not safe:
            return -(WIN - (moves + 2))
        if moves + 1 == H * W:
            return 0
        if depth <= 0:
            return self.evaluate(cur, mask, moves)

        upper = WIN - (moves + 3)
        if beta > upper:
            beta = upper
            if alpha >= beta:
                return beta

        key = cur + mask
        entry = self.tt.get(key)
        tt_move = 0
        if entry is not None:
            e_depth, e_flag, e_val, tt_move = entry
            if e_depth >= depth:
                if e_flag == 0:
                    return e_val
                if e_flag == 1 and e_val > alpha:
                    alpha = e_val
                elif e_flag == 2 and e_val < beta:
                    beta = e_val
                if alpha >= beta:
                    return e_val

        candidates = []
        for c in ORDER:
            mv = safe & COL_MASK[c]
            if mv:
                if mv == tt_move:
                    rank = 100
                else:
                    rank = winning_cells(cur | mv, mask | mv).bit_count()
                candidates.append((rank, mv))
        candidates.sort(key=lambda item: -item[0])

        alpha0 = alpha
        best = -INF
        best_move = 0
        next_cur = cur ^ mask
        for _, mv in candidates:
            val = -self.negamax(next_cur, mask | mv, moves + 1, depth - 1,
                                -beta, -alpha)
            if val > best:
                best, best_move = val, mv
                if val > alpha:
                    alpha = val
                    if alpha >= beta:
                        break
        if best <= alpha0:
            flag = 2
        elif best >= beta:
            flag = 1
        else:
            flag = 0
        if len(self.tt) > 1_500_000:
            self.tt.clear()
        self.tt[key] = (depth, flag, best, best_move)
        return best

    def _root(self, cur, mask, moves, depth, order):
        """Search every root move; return {column: score}."""
        scores = {}
        best = -INF
        for c in order:
            if mask & TOP_MASK[c]:
                continue
            self.current_col = c
            mv = (mask + (1 << (c * H1))) & COL_MASK[c]
            if alignment(cur | mv):
                scores[c] = WIN - (moves + 1)
            else:
                # alpha = best - 1 keeps exact scores for moves that tie
                # with the best one, so ties can be broken at random.
                alpha = -INF if best == -INF else best - 1
                scores[c] = -self.negamax(cur ^ mask, mask | mv, moves + 1,
                                          depth - 1, -INF, -alpha)
            best = max(best, scores[c])
        return scores

    def search(self, history, level="hard"):
        """Choose a move for the player to move after ``history``."""
        depth_limit, randomness, time_limit = LEVELS[level]
        cur, mask, moves = _position(history)
        self.nodes = 0
        legal = [c for c in ORDER if not mask & TOP_MASK[c]]
        if not legal:
            raise ValueError("the board is full")

        if time_limit is None:
            self.deadline = None
            scores = self._root(cur, mask, moves, depth_limit, ORDER)
            reached = depth_limit
        else:
            self.deadline = time.perf_counter() + time_limit
            scores, reached, order = None, 0, list(ORDER)
            for depth in range(1, depth_limit + 1):
                try:
                    found = self._root(cur, mask, moves, depth, order)
                except Timeout:
                    if self.cancelled:
                        raise
                    break
                scores, reached = found, depth
                order = sorted(found, key=lambda c: -found[c])
                if max(found.values()) > WIN - 50 or depth >= H * W - moves:
                    break
            if scores is None:
                scores = {c: 0 for c in legal}
            self.deadline = None

        best = max(scores.values())
        immediate_win = best >= WIN - (moves + 1)
        if randomness and not immediate_win and random.random() < randomness:
            sane = [c for c in scores if scores[c] > -(WIN - 50)]
            col = random.choice(sane or legal)
        else:
            col = random.choice([c for c in scores if scores[c] == best])
        self.current_col = col
        return SearchResult(col, scores[col], reached, self.nodes)
