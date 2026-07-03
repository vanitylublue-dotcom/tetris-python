"""
TETRIS
------
Classic Tetris built with Python + pygame.

Controls:
  Left / Right Arrow  - move piece
  Down Arrow          - soft drop
  Up Arrow / X         - rotate clockwise
  Z                    - rotate counter-clockwise
  Space                - hard drop
  C                    - hold piece
  P                    - pause
  R                    - restart after game over
  Esc                  - quit

Run:
  pip install pygame
  python tetris.py
"""

import pygame
import random
import copy

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
COLS, ROWS = 10, 20
CELL = 30
BOARD_PX_W, BOARD_PX_H = COLS * CELL, ROWS * CELL

SIDE_PANEL = 200
MARGIN = 20
WIN_W = BOARD_PX_W + SIDE_PANEL + MARGIN * 3
WIN_H = BOARD_PX_H + MARGIN * 2

FPS = 60

# Colors
BLACK = (15, 15, 20)
GRID_COLOR = (40, 40, 50)
WHITE = (240, 240, 240)
GRAY = (120, 120, 130)
RED = (230, 60, 60)

# Standard Tetris piece colors
COLORS = {
    "I": (0, 240, 240),
    "O": (240, 240, 0),
    "T": (160, 0, 240),
    "S": (0, 240, 0),
    "Z": (240, 0, 0),
    "J": (0, 0, 240),
    "L": (240, 160, 0),
}

# Each shape defined as a list of rotation states; each state is a list of
# (row, col) offsets from a pivot-ish origin. Using simple 4x4 bounding boxes.
SHAPES = {
    "I": [
        [(1, 0), (1, 1), (1, 2), (1, 3)],
        [(0, 2), (1, 2), (2, 2), (3, 2)],
        [(2, 0), (2, 1), (2, 2), (2, 3)],
        [(0, 1), (1, 1), (2, 1), (3, 1)],
    ],
    "O": [
        [(0, 1), (0, 2), (1, 1), (1, 2)],
        [(0, 1), (0, 2), (1, 1), (1, 2)],
        [(0, 1), (0, 2), (1, 1), (1, 2)],
        [(0, 1), (0, 2), (1, 1), (1, 2)],
    ],
    "T": [
        [(0, 1), (1, 0), (1, 1), (1, 2)],
        [(0, 1), (1, 1), (1, 2), (2, 1)],
        [(1, 0), (1, 1), (1, 2), (2, 1)],
        [(0, 1), (1, 0), (1, 1), (2, 1)],
    ],
    "S": [
        [(0, 1), (0, 2), (1, 0), (1, 1)],
        [(0, 1), (1, 1), (1, 2), (2, 2)],
        [(1, 1), (1, 2), (2, 0), (2, 1)],
        [(0, 0), (1, 0), (1, 1), (2, 1)],
    ],
    "Z": [
        [(0, 0), (0, 1), (1, 1), (1, 2)],
        [(0, 2), (1, 1), (1, 2), (2, 1)],
        [(1, 0), (1, 1), (2, 1), (2, 2)],
        [(0, 1), (1, 0), (1, 1), (2, 0)],
    ],
    "J": [
        [(0, 0), (1, 0), (1, 1), (1, 2)],
        [(0, 1), (0, 2), (1, 1), (2, 1)],
        [(1, 0), (1, 1), (1, 2), (2, 2)],
        [(0, 1), (1, 1), (2, 0), (2, 1)],
    ],
    "L": [
        [(0, 2), (1, 0), (1, 1), (1, 2)],
        [(0, 1), (1, 1), (2, 1), (2, 2)],
        [(1, 0), (1, 1), (1, 2), (2, 0)],
        [(0, 0), (0, 1), (1, 1), (2, 1)],
    ],
}

BAG = list(SHAPES.keys())


def new_bag():
    bag = BAG[:]
    random.shuffle(bag)
    return bag


class Piece:
    def __init__(self, kind):
        self.kind = kind
        self.rotation = 0
        # spawn near the top, roughly centered
        self.row = -2 if kind != "I" else -2
        self.col = 3

    def cells(self, rotation=None):
        rot = self.rotation if rotation is None else rotation
        return SHAPES[self.kind][rot % 4]

    def occupied(self, rotation=None, row=None, col=None):
        rot = self.rotation if rotation is None else rotation
        r0 = self.row if row is None else row
        c0 = self.col if col is None else col
        return [(r0 + dr, c0 + dc) for dr, dc in self.cells(rot)]


class Board:
    def __init__(self):
        self.grid = [[None for _ in range(COLS)] for _ in range(ROWS)]

    def valid(self, cells):
        for r, c in cells:
            if c < 0 or c >= COLS or r >= ROWS:
                return False
            if r >= 0 and self.grid[r][c] is not None:
                return False
        return True

    def lock(self, piece):
        for r, c in piece.occupied():
            if r >= 0:
                self.grid[r][c] = piece.kind

    def clear_lines(self):
        full_rows = [r for r in range(ROWS) if all(self.grid[r][c] for c in range(COLS))]
        for r in full_rows:
            del self.grid[r]
            self.grid.insert(0, [None for _ in range(COLS)])
        return len(full_rows)


SCORE_TABLE = {0: 0, 1: 100, 2: 300, 3: 500, 4: 800}


class Game:
    def __init__(self):
        self.board = Board()
        self.bag = new_bag()
        self.next_bag = new_bag()
        self.current = self._spawn()
        self.hold_kind = None
        self.can_hold = True
        self.score = 0
        self.lines_cleared = 0
        self.level = 1
        self.game_over = False
        self.paused = False
        self.fall_time = 0
        self.fall_speed = 800  # ms per gravity drop, decreases with level

    def _next_kind(self):
        if not self.bag:
            self.bag = self.next_bag
            self.next_bag = new_bag()
        return self.bag.pop(0)

    def _spawn(self):
        kind = self._next_kind()
        return Piece(kind)

    def peek_next(self):
        if self.bag:
            return self.bag[0]
        return self.next_bag[0]

    def move(self, dr, dc):
        cells = self.current.occupied(row=self.current.row + dr, col=self.current.col + dc)
        if self.board.valid(cells):
            self.current.row += dr
            self.current.col += dc
            return True
        return False

    def rotate(self, direction=1):
        new_rot = (self.current.rotation + direction) % 4
        # simple wall-kick attempts
        kicks = [0, -1, 1, -2, 2]
        for kick in kicks:
            cells = self.current.occupied(rotation=new_rot, col=self.current.col + kick)
            if self.board.valid(cells):
                self.current.rotation = new_rot
                self.current.col += kick
                return True
        return False

    def hard_drop(self):
        dist = 0
        while self.move(1, 0):
            dist += 1
        self.score += dist * 2
        self.lock_piece()

    def lock_piece(self):
        self.board.lock(self.current)
        cleared = self.board.clear_lines()
        if cleared:
            self.lines_cleared += cleared
            self.score += SCORE_TABLE[cleared] * self.level
            new_level = 1 + self.lines_cleared // 10
            if new_level != self.level:
                self.level = new_level
                self.fall_speed = max(100, 800 - (self.level - 1) * 70)
        self.current = self._spawn()
        self.can_hold = True
        if not self.board.valid(self.current.occupied()):
            self.game_over = True

    def hold(self):
        if not self.can_hold:
            return
        if self.hold_kind is None:
            self.hold_kind = self.current.kind
            self.current = self._spawn()
        else:
            self.hold_kind, kind = self.current.kind, self.hold_kind
            self.current = Piece(kind)
        self.can_hold = False

    def ghost_row(self):
        r = self.current.row
        while self.board.valid(self.current.occupied(row=r + 1)):
            r += 1
        return r

    def update(self, dt_ms):
        if self.game_over or self.paused:
            return
        self.fall_time += dt_ms
        if self.fall_time >= self.fall_speed:
            self.fall_time = 0
            if not self.move(1, 0):
                self.lock_piece()

    def reset(self):
        self.__init__()


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

def draw_cell(surf, x, y, color, size=CELL):
    pygame.draw.rect(surf, color, (x, y, size, size))
    pygame.draw.rect(surf, tuple(max(0, c - 40) for c in color), (x, y, size, size), 2)


def draw_board(surf, game, origin_x, origin_y):
    pygame.draw.rect(surf, (25, 25, 32), (origin_x, origin_y, BOARD_PX_W, BOARD_PX_H))
    for r in range(ROWS):
        for c in range(COLS):
            x, y = origin_x + c * CELL, origin_y + r * CELL
            pygame.draw.rect(surf, GRID_COLOR, (x, y, CELL, CELL), 1)
            kind = game.board.grid[r][c]
            if kind:
                draw_cell(surf, x, y, COLORS[kind])

    # ghost piece
    if not game.game_over:
        gr = game.ghost_row()
        for dr, dc in game.current.cells():
            r, c = gr + dr, game.current.col + dc
            if r >= 0:
                x, y = origin_x + c * CELL, origin_y + r * CELL
                rect = pygame.Rect(x, y, CELL, CELL)
                pygame.draw.rect(surf, COLORS[game.current.kind], rect, 2)

        # active piece
        for r, c in game.current.occupied():
            if r >= 0:
                x, y = origin_x + c * CELL, origin_y + r * CELL
                draw_cell(surf, x, y, COLORS[game.current.kind])

    pygame.draw.rect(surf, WHITE, (origin_x, origin_y, BOARD_PX_W, BOARD_PX_H), 3)


def draw_mini_piece(surf, kind, x, y, box=90):
    pygame.draw.rect(surf, (25, 25, 32), (x, y, box, box))
    pygame.draw.rect(surf, GRAY, (x, y, box, box), 2)
    cells = SHAPES[kind][0]
    min_r = min(r for r, c in cells)
    min_c = min(c for r, c in cells)
    size = 20
    for r, c in cells:
        cx = x + (c - min_c) * size + 15
        cy = y + (r - min_r) * size + 15
        draw_cell(surf, cx, cy, COLORS[kind], size)


def draw_text(surf, text, x, y, font, color=WHITE):
    img = font.render(text, True, color)
    surf.blit(img, (x, y))


def draw_side_panel(surf, game, panel_x, font, big_font):
    y = MARGIN
    draw_text(surf, "TETRIS", panel_x, y, big_font)
    y += 50

    draw_text(surf, "NEXT", panel_x, y, font)
    y += 30
    draw_mini_piece(surf, game.peek_next(), panel_x, y)
    y += 110

    draw_text(surf, "HOLD", panel_x, y, font)
    y += 30
    if game.hold_kind:
        draw_mini_piece(surf, game.hold_kind, panel_x, y)
    else:
        pygame.draw.rect(surf, (25, 25, 32), (panel_x, y, 90, 90))
        pygame.draw.rect(surf, GRAY, (panel_x, y, 90, 90), 2)
    y += 110

    draw_text(surf, f"SCORE", panel_x, y, font)
    y += 25
    draw_text(surf, f"{game.score}", panel_x, y, font, (255, 220, 100))
    y += 40

    draw_text(surf, f"LEVEL", panel_x, y, font)
    y += 25
    draw_text(surf, f"{game.level}", panel_x, y, font, (255, 220, 100))
    y += 40

    draw_text(surf, f"LINES", panel_x, y, font)
    y += 25
    draw_text(surf, f"{game.lines_cleared}", panel_x, y, font, (255, 220, 100))
    y += 50

    draw_text(surf, "Controls:", panel_x, y, font, GRAY)
    y += 22
    for line in ["<- -> move", "Down: soft drop", "Up/X: rotate CW", "Z: rotate CCW",
                 "Space: hard drop", "C: hold", "P: pause"]:
        draw_text(surf, line, panel_x, y, pygame.font.SysFont("consolas", 14), GRAY)
        y += 18


def main():
    pygame.init()
    pygame.display.set_caption("Tetris")
    screen = pygame.display.set_mode((WIN_W, WIN_H))
    clock = pygame.time.Clock()

    font = pygame.font.SysFont("consolas", 20, bold=True)
    big_font = pygame.font.SysFont("consolas", 30, bold=True)
    game_over_font = pygame.font.SysFont("consolas", 40, bold=True)

    game = Game()

    board_x, board_y = MARGIN, MARGIN
    panel_x = board_x + BOARD_PX_W + MARGIN * 2

    running = True
    das_timer = {}  # key repeat timers for smooth left/right movement
    REPEAT_DELAY = 160
    REPEAT_RATE = 45

    while running:
        dt = clock.tick(FPS)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r and game.game_over:
                    game.reset()
                elif event.key == pygame.K_p and not game.game_over:
                    game.paused = not game.paused
                elif not game.game_over and not game.paused:
                    if event.key == pygame.K_LEFT:
                        game.move(0, -1)
                        das_timer[pygame.K_LEFT] = -REPEAT_DELAY
                    elif event.key == pygame.K_RIGHT:
                        game.move(0, 1)
                        das_timer[pygame.K_RIGHT] = -REPEAT_DELAY
                    elif event.key == pygame.K_DOWN:
                        if game.move(1, 0):
                            game.score += 1
                    elif event.key in (pygame.K_UP, pygame.K_x):
                        game.rotate(1)
                    elif event.key == pygame.K_z:
                        game.rotate(-1)
                    elif event.key == pygame.K_SPACE:
                        game.hard_drop()
                    elif event.key == pygame.K_c:
                        game.hold()
            elif event.type == pygame.KEYUP:
                if event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    das_timer.pop(event.key, None)

        # handle held-down left/right for smooth repeat movement
        keys = pygame.key.get_pressed()
        if not game.game_over and not game.paused:
            for key, dc in ((pygame.K_LEFT, -1), (pygame.K_RIGHT, 1)):
                if keys[key] and key in das_timer:
                    das_timer[key] += dt
                    if das_timer[key] >= 0:
                        game.move(0, dc)
                        das_timer[key] = -REPEAT_RATE

            game.update(dt)

        # ---------------- draw ----------------
        screen.fill(BLACK)
        draw_board(screen, game, board_x, board_y)
        draw_side_panel(screen, game, panel_x, font, big_font)

        if game.paused:
            overlay = pygame.Surface((BOARD_PX_W, BOARD_PX_H), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 160))
            screen.blit(overlay, (board_x, board_y))
            draw_text(screen, "PAUSED", board_x + BOARD_PX_W // 2 - 70, board_y + BOARD_PX_H // 2 - 20, game_over_font)

        if game.game_over:
            overlay = pygame.Surface((BOARD_PX_W, BOARD_PX_H), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            screen.blit(overlay, (board_x, board_y))
            draw_text(screen, "GAME OVER", board_x + BOARD_PX_W // 2 - 110, board_y + BOARD_PX_H // 2 - 40, game_over_font, RED)
            draw_text(screen, "Press R to restart", board_x + BOARD_PX_W // 2 - 90, board_y + BOARD_PX_H // 2 + 10, font)

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
