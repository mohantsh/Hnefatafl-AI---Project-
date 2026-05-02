from copy import deepcopy

EMPTY    = 0
ATTACKER = 1
DEFENDER = 2
KING     = 3

BOARD_SIZE = 11
CENTER     = (5, 5)
CORNERS    = {(0,0), (0,10), (10,0), (10,10)}
RESTRICTED = CORNERS | {CENTER}


def create_initial_board():
    board = [[EMPTY] * BOARD_SIZE for _ in range(BOARD_SIZE)]

    attacker_squares = [
        (0,3),(0,4),(0,5),(0,6),(0,7),(1,5),
        (10,3),(10,4),(10,5),(10,6),(10,7),(9,5),
        (3,0),(4,0),(5,0),(6,0),(7,0),(5,1),
        (3,10),(4,10),(5,10),(6,10),(7,10),(5,9),
    ]
    for r, c in attacker_squares:
        board[r][c] = ATTACKER

    defender_squares = [
        (3,5),(4,5),(5,3),(5,4),(5,6),(5,7),
        (6,5),(7,5),(4,4),(4,6),(6,4),(6,6),
    ]
    for r, c in defender_squares:
        board[r][c] = DEFENDER

    board[5][5] = KING
    return board


class GameState:
    def __init__(self, board=None, current_player='attacker'):
        self.board          = board if board is not None else create_initial_board()
        self.current_player = current_player
        self.winner         = None
        self.move_count     = 0
        self.king_pos       = self._find_king()

    def _find_king(self):
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                if self.board[r][c] == KING:
                    return (r, c)
        return None

    def clone(self):
        ns = GameState.__new__(GameState)
        ns.board          = deepcopy(self.board)
        ns.current_player = self.current_player
        ns.winner         = self.winner
        ns.move_count     = self.move_count
        ns.king_pos       = self.king_pos
        return ns

    def get_piece(self, r, c):
        return self.board[r][c]

    def is_empty(self, r, c):
        return self.board[r][c] == EMPTY

    def in_bounds(self, r, c):
        return 0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE

    def is_corner(self, r, c):
        return (r, c) in CORNERS

    def is_throne(self, r, c):
        return (r, c) == CENTER

    def side_of(self, piece):
        if piece == ATTACKER:
            return 'attacker'
        if piece in (DEFENDER, KING):
            return 'defender'
        return None

    def get_moves(self, r, c):
        piece = self.board[r][c]
        if piece == EMPTY:
            return []
        is_king = (piece == KING)
        moves = []
        for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
            nr, nc = r + dr, c + dc
            while self.in_bounds(nr, nc) and self.board[nr][nc] == EMPTY:
                if (nr, nc) in RESTRICTED and not is_king:
                    nr += dr
                    nc += dc
                    continue
                moves.append((nr, nc))
                nr += dr
                nc += dc
        return moves

    def get_all_moves(self, player=None):
        player = player or self.current_player
        result = []
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                piece = self.board[r][c]
                if self.side_of(piece) == player:
                    for tr, tc in self.get_moves(r, c):
                        result.append((r, c, tr, tc))
        return result

    def apply_move(self, fr, fc, tr, tc):
        ns = self.clone()
        piece = ns.board[fr][fc]
        ns.board[fr][fc] = EMPTY
        ns.board[tr][tc] = piece
        if piece == KING:
            ns.king_pos = (tr, tc)
        for cr, cc in _find_captures(ns.board, tr, tc):
            ns.board[cr][cc] = EMPTY
        ns.winner     = _check_winner(ns.board, ns.king_pos)
        ns.move_count = self.move_count + 1
        ns.current_player = 'defender' if self.current_player == 'attacker' else 'attacker'
        return ns

    def print_board(self):
        symbols = {EMPTY: '.', ATTACKER: 'A', DEFENDER: 'D', KING: 'K'}
        print('   ' + ' '.join(f'{c:2}' for c in range(BOARD_SIZE)))
        print('   ' + '--' * BOARD_SIZE)
        for r in range(BOARD_SIZE):
            row_str = ' '.join(symbols[self.board[r][c]] for c in range(BOARD_SIZE))
            print(f'{r:2} | {row_str}')
        print()

    def summary(self):
        attackers = sum(1 for r in range(BOARD_SIZE) for c in range(BOARD_SIZE) if self.board[r][c] == ATTACKER)
        defenders = sum(1 for r in range(BOARD_SIZE) for c in range(BOARD_SIZE) if self.board[r][c] == DEFENDER)
        print(f"Move #{self.move_count} | Turn: {self.current_player} | "
              f"Attackers: {attackers} | Defenders: {defenders} | "
              f"King: {self.king_pos} | Winner: {self.winner}")


def _side_of_piece(piece):
    if piece == ATTACKER:
        return 'attacker'
    if piece in (DEFENDER, KING):
        return 'defender'
    return None


def _is_hostile_to(piece, board, r, c):
    if not (0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE):
        return False
    if (r, c) in CORNERS:
        return True
    if (r, c) == CENTER:
        return True
    target = board[r][c]
    if target != EMPTY:
        target_side = _side_of_piece(target)
        if target_side and target_side != _side_of_piece(piece):
            return True
    return False


def _find_captures(board, moved_r, moved_c):
    moved_piece = board[moved_r][moved_c]
    moved_side  = _side_of_piece(moved_piece)
    captured    = []
    for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
        nr, nc = moved_r + dr, moved_c + dc
        if not (0 <= nr < BOARD_SIZE and 0 <= nc < BOARD_SIZE):
            continue
        neighbor = board[nr][nc]
        if neighbor == EMPTY:
            continue
        neighbor_side = _side_of_piece(neighbor)
        if neighbor_side is None or neighbor_side == moved_side:
            continue
        if neighbor == KING:
            continue
        if _is_hostile_to(neighbor, board, nr + dr, nc + dc):
            captured.append((nr, nc))
    return captured


def _check_king_capture(board, king_pos):
    if king_pos is None:
        return True
    kr, kc = king_pos
    required = [
        (kr + dr, kc + dc)
        for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]
        if 0 <= kr + dr < BOARD_SIZE and 0 <= kc + dc < BOARD_SIZE
    ]
    for nr, nc in required:
        if board[nr][nc] != ATTACKER and (nr, nc) != CENTER:
            return False
    return True


def _check_winner(board, king_pos):
    if king_pos and king_pos in CORNERS:
        return 'defender'
    if king_pos is None or _check_king_capture(board, king_pos):
        return 'attacker'
    return None


if __name__ == '__main__':
    gs = GameState()
    gs.print_board()
    gs.summary()
