"""The game window: menus, the board, animation, input and the AI."""

import json
import math
import os
import random
import threading
import time
from pathlib import Path

import pygame

from connectfour import gfx
from connectfour.ai import Engine, LEVELS
from connectfour.audio import Audio
from connectfour.rules import COLS, EMPTY, PLAYER_ONE, PLAYER_TWO, ROWS
from connectfour.rules import Game, other

W, H = 1280, 800
CELL, PAD, HOLE_R, DISC_R = 84, 24, 37, 35
BOARD_W, BOARD_H = COLS * CELL + 2 * PAD, ROWS * CELL + 2 * PAD
BX, BY = (W - BOARD_W) // 2, 178
GHOST_Y = BY - 50
GRAVITY = 4300.0

TEXT = (238, 242, 255)
MUTED = (141, 156, 198)
ACCENT = (86, 132, 255)
PIECE = {
    PLAYER_ONE: {"base": (232, 64, 56), "light": (255, 140, 128),
                 "dark": (140, 26, 20), "ui": (255, 120, 108)},
    PLAYER_TWO: {"base": (255, 196, 36), "light": (255, 232, 140),
                 "dark": (170, 116, 0), "ui": (255, 214, 92)},
}
LEVEL_NAMES = {"easy": "Asan", "medium": "Orta", "hard": "Çətin",
               "master": "Usta"}
LEVEL_INFO = {
    "easy": "Yeni başlayanlar üçün. Tez-tez səhv edir.",
    "medium": "Bir neçə gediş qabağı görür.",
    "hard": "Tələ qurur və sənin tələlərini görür.",
    "master": "Dərin hesablayır. Onu udmaq əsl uğurdur.",
}


def resource(*parts):
    """Path to a file in the package's asset folder."""
    return Path(__file__).resolve().parent.joinpath("assets", *parts)


def data_file():
    """Where the scores are kept between sessions."""
    default = Path.home() / ".local" / "share"
    root = Path(os.environ.get("XDG_DATA_HOME", default))
    folder = root / "connectfour"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / "stats.json"


def ease_out(t):
    """Cubic ease-out."""
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def col_x(col):
    """Screen x of the middle of a column."""
    return BX + PAD + col * CELL + CELL / 2


def row_y(row):
    """Screen y of the middle of a row."""
    return BY + PAD + row * CELL + CELL / 2


class Stats:
    """Wins, losses and draws per difficulty, saved as JSON."""

    def __init__(self):
        """Load the saved statistics (or start fresh)."""
        self.path = data_file()
        try:
            self.data = json.loads(self.path.read_text())
        except (OSError, ValueError):
            self.data = {}
        for level in LEVELS:
            self.data.setdefault(level, {"win": 0, "loss": 0, "draw": 0})

    def record(self, level, result):
        """Add one result ("win", "loss" or "draw") and save."""
        self.data[level][result] += 1
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, indent=2))
        tmp.replace(self.path)


class Assets:
    """Fonts and generated sprites."""

    def __init__(self):
        """Load fonts and draw every sprite once."""
        f = resource("fonts")
        self.fonts = {}
        for key, name, size in (
                ("title", "InterDisplay-Black.otf", 76),
                ("h1", "InterDisplay-Bold.otf", 44),
                ("h2", "Inter-Bold.otf", 26),
                ("btn", "Inter-SemiBold.otf", 20),
                ("body", "Inter-Medium.otf", 17),
                ("small", "Inter-Medium.otf", 14),
                ("score", "InterDisplay-Black.otf", 54)):
            self.fonts[key] = pygame.font.Font(str(f / name), size)
        self.bg = gfx.background(W, H, (13, 21, 46), (5, 8, 20),
                                 (30, 52, 120), (W / 2, BY + BOARD_H / 2))
        self.board = gfx.board_front(COLS, ROWS, CELL, PAD, HOLE_R,
                                     (52, 108, 255), (30, 74, 214))
        self.discs = {p: gfx.disc(DISC_R, c["base"], c["light"], c["dark"])
                      for p, c in PIECE.items()}
        self.small = {p: gfx.disc(22, c["base"], c["light"], c["dark"])
                      for p, c in PIECE.items()}
        self.glows = {p: gfx.glow(70, c["base"]) for p, c in PIECE.items()}
        self.white_glow = gfx.glow(60, (255, 255, 255))
        self.shadow = gfx.soft_shadow(DISC_R)
        self.panel = gfx.panel(250, 330, 22, (16, 26, 58, 215),
                               (255, 255, 255, 22))
        self.card = gfx.panel(520, 270, 28, (14, 22, 50, 240),
                              (255, 255, 255, 30))
        self.dim = pygame.Surface((DISC_R * 2 + 4, DISC_R * 2 + 4),
                                  pygame.SRCALPHA)
        pygame.draw.circle(self.dim, (4, 8, 20, 150),
                           (DISC_R + 2, DISC_R + 2), DISC_R)
        self.text_cache = {}

    def text(self, font, string, color=TEXT):
        """Render text once and reuse it."""
        key = (font, string, color)
        surf = self.text_cache.get(key)
        if surf is None:
            surf = self.fonts[font].render(string, True, color)
            if len(self.text_cache) > 400:
                self.text_cache.clear()
            self.text_cache[key] = surf
        return surf


class Button:
    """A rounded button with hover animation and sounds."""

    def __init__(self, label, center, action, size=(320, 58), style="main"):
        """Create a button centred on ``center``."""
        self.label = label
        self.rect = pygame.Rect(0, 0, *size)
        self.rect.center = center
        self.action = action
        self.style = style
        self.hover = 0.0
        self.hot = False
        self.surfs = {}

    def _surf(self, focused):
        """Background surface (cached per state)."""
        if focused not in self.surfs:
            w, h = self.rect.size
            if self.style == "main":
                fill = (66, 112, 255, 255) if focused else (26, 40, 86, 235)
            else:
                fill = (40, 58, 112, 255) if focused else (20, 30, 66, 220)
            border = (255, 255, 255, 60 if focused else 28)
            self.surfs[focused] = gfx.panel(w, h, h // 2, fill, border)
        return self.surfs[focused]

    def update(self, dt, mouse, focused):
        """Animate the hover state; return True when newly hovered."""
        inside = self.rect.collidepoint(mouse)
        newly = inside and not self.hot
        self.hot = inside
        target = 1.0 if (inside or focused) else 0.0
        self.hover += (target - self.hover) * min(1.0, dt * 14)
        return newly

    def draw(self, screen, assets, focused):
        """Draw the button."""
        scale = 1 + 0.04 * self.hover
        surf = self._surf(focused or self.hot)
        if scale != 1:
            size = (int(self.rect.w * scale), int(self.rect.h * scale))
            surf = pygame.transform.smoothscale(surf, size)
        screen.blit(surf, surf.get_rect(center=self.rect.center))
        font = "btn" if self.style == "main" else "body"
        label = assets.text(font, self.label)
        screen.blit(label, label.get_rect(center=self.rect.center))


class Menu:
    """A vertical list of buttons with mouse and keyboard focus."""

    def __init__(self, buttons):
        """Wrap a list of buttons."""
        self.buttons = buttons
        self.focus = 0

    def update(self, dt, app):
        """Animate; play the hover sound when the mouse enters a button."""
        mouse = app.mouse()
        for i, b in enumerate(self.buttons):
            if b.update(dt, mouse, i == self.focus):
                self.focus = i
                app.audio.play("ui_hover", 0.6)

    def event(self, event, app):
        """Handle keys and clicks; return True if consumed."""
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_DOWN, pygame.K_s, pygame.K_TAB):
                self.focus = (self.focus + 1) % len(self.buttons)
                app.audio.play("ui_hover", 0.6)
                return True
            if event.key in (pygame.K_UP, pygame.K_w):
                self.focus = (self.focus - 1) % len(self.buttons)
                app.audio.play("ui_hover", 0.6)
                return True
            if event.key in (pygame.K_RETURN, pygame.K_SPACE,
                             pygame.K_KP_ENTER):
                self.activate(self.buttons[self.focus], app)
                return True
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for b in self.buttons:
                if b.rect.collidepoint(app.mouse()):
                    self.activate(b, app)
                    return True
        return False

    @staticmethod
    def activate(button, app):
        """Run a button's action with a click sound."""
        app.audio.play("ui_click")
        button.action()

    def draw(self, screen, assets):
        """Draw all buttons."""
        for i, b in enumerate(self.buttons):
            b.draw(screen, assets, i == self.focus)


# =================================================================== menu


class MenuScene:
    """Title screen, mode selection and difficulty selection."""

    def __init__(self, app):
        """Build the main page."""
        self.app = app
        self.time = 0.0
        self.page = None
        self.floaters = [self._floater() for _ in range(10)]
        app.audio.music("menu.ogg")
        self.main_page()

    def _floater(self):
        """A disc drifting slowly in the background."""
        player = random.choice((PLAYER_ONE, PLAYER_TWO))
        disc = self.app.assets.discs[player]
        size = int(disc.get_width() * random.uniform(0.5, 1.1))
        img = pygame.transform.smoothscale(disc, (size, size))
        img.set_alpha(38)
        return {"x": random.uniform(0, W), "y": random.uniform(0, H),
                "vx": random.uniform(-12, 12), "vy": random.uniform(-8, 8),
                "img": img}

    def main_page(self):
        """Mode selection."""
        cx, y = 640, 430
        self.page = "main"
        self.menu = Menu([
            Button("Kompüterə qarşı", (cx, y), self.level_page),
            Button("İki oyunçu", (cx, y + 74),
                   lambda: self.app.start_game(None)),
            Button("Çıxış", (cx, y + 148), self.app.quit, style="ghost"),
        ])

    def level_page(self):
        """Difficulty selection."""
        self.page = "level"
        buttons = []
        for i, level in enumerate(LEVELS):
            buttons.append(Button(
                LEVEL_NAMES[level], (640, 360 + i * 70),
                lambda lv=level: self.app.start_game(lv), size=(300, 56)))
        buttons.append(Button("Geri", (640, 360 + 4 * 70 + 10),
                              self.back, size=(200, 48), style="ghost"))
        self.menu = Menu(buttons)
        self.menu.focus = 1

    def back(self):
        """Return to the main page."""
        self.app.audio.play("ui_back")
        self.main_page()

    def event(self, event):
        """Handle input."""
        if (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
                and self.page == "level"):
            self.back()
            return
        self.menu.event(event, self.app)

    def update(self, dt):
        """Animate the background and buttons."""
        self.time += dt
        for f in self.floaters:
            f["x"] = (f["x"] + f["vx"] * dt) % (W + 100)
            f["y"] = (f["y"] + f["vy"] * dt) % (H + 100)
        self.menu.update(dt, self.app)

    def draw(self, screen):
        """Draw the title screen."""
        a = self.app.assets
        screen.blit(a.bg, (0, 0))
        for f in self.floaters:
            screen.blit(f["img"], (f["x"] - 50, f["y"] - 50))

        # Logo: four discs fall into a row, then the title.
        for i in range(4):
            t = ease_out((self.time - 0.15 * i) / 0.55)
            p = PLAYER_ONE if i % 2 == 0 else PLAYER_TWO
            x = 640 - 150 + i * 100
            y = -80 + (130 - -80) * t
            img = a.small[p]
            screen.blit(img, img.get_rect(center=(x, y)))
        title = a.text("title", "CONNECT FOUR")
        alpha = int(255 * ease_out((self.time - 0.5) / 0.6))
        title.set_alpha(alpha)
        screen.blit(title, title.get_rect(center=(640, 225)))
        sub = "Səviyyəni seç" if self.page == "level" else \
            "Dördü bir xəttə düz"
        s = a.text("body", sub, MUTED)
        screen.blit(s, s.get_rect(center=(640, 290)))

        self.menu.draw(screen, a)
        if self.page == "level":
            level = list(LEVELS)[min(self.menu.focus, 3)]
            info = a.text("small", LEVEL_INFO[level], MUTED)
            screen.blit(info, info.get_rect(center=(640, 690)))
            st = self.app.stats.data[level]
            rec = a.text("small", f"Rekord: {st['win']} qələbə · "
                         f"{st['loss']} məğlubiyyət · {st['draw']} heç-heçə",
                         MUTED)
            screen.blit(rec, rec.get_rect(center=(640, 716)))
        hint = a.text("small", "F11 tam ekran   ·   M səs   ·   "
                      "F12 ekran şəkli", (90, 104, 150))
        screen.blit(hint, hint.get_rect(center=(640, 762)))
        credit = a.text("small", "Musiqi: Kevin MacLeod (incompetech.com), "
                        "CC BY 4.0   ·   Səslər: Kenney (CC0)",
                        (70, 82, 122))
        screen.blit(credit, credit.get_rect(center=(640, 785)))


# =================================================================== game


class Falling:
    """A disc dropping into the board, with gravity and a bounce."""

    def __init__(self, player, col, row, y):
        """Start a fall at height ``y``."""
        self.player, self.col, self.row = player, col, row
        self.y = y
        self.vy = 220.0
        self.target = row_y(row)
        self.landed = False
        self.impacts = 0


class GameScene:
    """One match: board, panels, AI, animation and the result card."""

    def __init__(self, app, level):
        """Start a match against the computer (level) or a friend."""
        self.app = app
        self.level = level
        self.score = {PLAYER_ONE: 0, PLAYER_TWO: 0}
        self.round_first = PLAYER_ONE
        self.engine = Engine()
        app.audio.music("game.ogg")
        self.new_round(first=PLAYER_ONE)

    # ----------------------------------------------------------- setup

    def new_round(self, first):
        """Reset the board for a new round."""
        self.game = Game(first)
        self.state = "turn"
        self.falling = None
        self.selected = 3
        self.ghost_x = col_x(3)
        self.time = 0.0
        self.elapsed = 0.0
        self.shake = 0.0
        self.end_t = 0.0
        self.particles = []
        self.clearing = []
        self.hint_col = None
        self.hint_t = 0.0
        self.hint_thread = None
        self.ai_thread = None
        self.ai_result = None
        self.ai_since = 0.0
        self.ai_hover = 3
        self.ai_hover_t = 0.0
        self.forced = None
        self.message = ""
        self.message_t = 0.0
        self.paused = False
        self.card_menu = None
        self.last = None
        self.begin_turn()

    def is_ai(self, player):
        """True if ``player`` is controlled by the computer."""
        return self.level is not None and player == PLAYER_TWO

    def name(self, player):
        """Display name of a player."""
        if self.level is None:
            return "Qırmızı" if player == PLAYER_ONE else "Sarı"
        return "Sən" if player == PLAYER_ONE else "Kompüter"

    def begin_turn(self):
        """Start the current player's turn."""
        self.hint_col = None
        if self.is_ai(self.game.current):
            self.state = "ai"
            self.ai_result = None
            self.ai_since = 0.0
            self.ai_hover_t = 0.0
            history = list(self.game.history)
            self.engine.cancelled = False

            def think():
                try:
                    self.ai_result = self.engine.search(history, self.level)
                except Exception:   # cancelled or failed: fall back
                    self.ai_result = None
            self.ai_thread = threading.Thread(target=think, daemon=True)
            self.ai_thread.start()
        else:
            self.state = "turn"

    def cancel_ai(self):
        """Stop a running search (undo, restart, leaving)."""
        self.engine.cancelled = True
        if self.ai_thread is not None:
            self.ai_thread.join(timeout=2)
        self.ai_thread = None

    # --------------------------------------------------------- actions

    def drop(self, col):
        """Drop the current player's disc into ``col``."""
        if not self.game.can_play(col):
            self.app.audio.play("ui_error", 0.8)
            self.say("Bu sütun doludur")
            return
        row = self.game.landing_row(col)
        self.falling = Falling(self.game.current, col, row, GHOST_Y)
        self.state = "falling"
        self.hint_col = None

    def say(self, text):
        """Show a short message under the board."""
        self.message = text
        self.message_t = 2.0

    def undo(self):
        """Take back the last move (and the computer's reply)."""
        if self.state != "turn" or not self.game.history:
            return
        # Against the computer, take back moves until it is the human's
        # turn again (the computer's reply and the human's own move).
        while self.game.history:
            row, col = self.game.undo()
            self.app.audio.play("disc_pickup", 0.8, (col - 3) / 3.5)
            if self.level is None or self.game.current == PLAYER_ONE:
                break
        self.last = self.game.last_move()
        self.forced = None
        self.begin_turn()

    def hint(self):
        """Ask the engine for the best move for the human player."""
        if self.state != "turn" or self.hint_thread is not None:
            return
        game = self.game
        history = list(game.history)

        def think():
            result = Engine().search(history, "hard")
            if self.game is not game or self.app.scene is not self:
                return          # a new round has started, or the menu
            if game.history != history or self.state != "turn":
                self.hint_thread = None
                return
            self.hint_col = result.col
            self.hint_t = 0.0
            self.hint_thread = None
            self.app.audio.play("hint", 0.8, (result.col - 3) / 3.5)
        self.hint_thread = threading.Thread(target=think, daemon=True)
        self.hint_thread.start()

    def restart(self):
        """Start the next round with a board-clearing animation."""
        self.cancel_ai()
        self.clearing = []
        for row in range(ROWS):
            for col in range(COLS):
                p = self.game.grid[row][col]
                if p != EMPTY:
                    self.clearing.append({
                        "p": p, "x": col_x(col), "y": row_y(row),
                        "vy": random.uniform(-40, 40),
                        "delay": (ROWS - 1 - row) * 0.035
                        + random.uniform(0, 0.04)})
        if self.clearing:
            for i in range(3):
                self.app.audio.play("board_clear", 0.9 - i * 0.2,
                                    random.uniform(-0.5, 0.5))
        self.round_first = other(self.round_first)
        clearing = self.clearing
        self.new_round(self.round_first)
        self.clearing = clearing

    def leave(self):
        """Back to the main menu."""
        self.cancel_ai()
        self.app.audio.play("ui_back")
        self.app.scene = MenuScene(self.app)

    # ---------------------------------------------------------- events

    def event(self, event):
        """Handle input."""
        if self.card_menu is not None and self.state == "over" \
                and self.end_t > 1.7:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.leave()
                return
            self.card_menu.event(event, self.app)
            return
        if self.paused:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.paused = False
                self.app.audio.play("ui_close")
                return
            self.pause_menu.event(event, self.app)
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.open_pause()
            elif event.key in (pygame.K_u, pygame.K_BACKSPACE) or (
                    event.key == pygame.K_z and event.mod & pygame.KMOD_CTRL):
                self.undo()
            elif event.key == pygame.K_h:
                self.hint()
            elif self.state == "turn":
                if pygame.K_1 <= event.key <= pygame.K_7:
                    self.selected = event.key - pygame.K_1
                    self.drop(self.selected)
                elif event.key in (pygame.K_LEFT, pygame.K_a):
                    self.selected = max(0, self.selected - 1)
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    self.selected = min(COLS - 1, self.selected + 1)
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE,
                                   pygame.K_DOWN, pygame.K_KP_ENTER):
                    self.drop(self.selected)
        elif event.type == pygame.MOUSEMOTION and self.state == "turn":
            col = self.column_at(self.app.mouse()[0])
            if col is not None:
                self.selected = col
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = self.app.mouse()
            for rect, action in self.hud_buttons():
                if rect.collidepoint(mx, my):
                    self.app.audio.play("ui_click")
                    action()
                    return
            col = self.column_at(mx)
            if self.state == "turn" and col is not None:
                self.selected = col
                self.drop(col)

    def open_pause(self):
        """Show the pause menu."""
        self.paused = True
        self.pause_bg = None
        self.app.audio.play("ui_open")
        self.pause_menu = Menu([
            Button("Davam et", (640, 360), self.resume),
            Button("Yenidən başla", (640, 432), self.restart_from_pause),
            Button("Əsas menyu", (640, 504), self.leave, style="ghost"),
        ])

    def resume(self):
        """Close the pause menu."""
        self.paused = False

    def restart_from_pause(self):
        """Restart the current round from the pause menu."""
        self.paused = False
        self.restart()

    @staticmethod
    def column_at(x):
        """Column under screen x, or None."""
        if BX <= x < BX + BOARD_W:
            return max(0, min(COLS - 1, int((x - BX - PAD) // CELL)))
        return None

    def hud_buttons(self):
        """Clickable areas of the bottom bar."""
        y = 772
        return [(pygame.Rect(640 - 230, y - 18, 140, 36), self.undo),
                (pygame.Rect(640 - 70, y - 18, 140, 36), self.hint),
                (pygame.Rect(640 + 90, y - 18, 140, 36), self.open_pause)]

    # ---------------------------------------------------------- update

    def update(self, dt):
        """Advance the simulation."""
        if self.paused:
            self.pause_menu.update(dt, self.app)
            return
        self.time += dt
        if self.state != "over":
            self.elapsed += dt
        self.shake *= math.exp(-dt * 14)
        self.message_t -= dt
        self.hint_t += dt
        self.update_clearing(dt)
        self.update_particles(dt)

        if self.state == "turn":
            target = col_x(self.selected)
            self.ghost_x += (target - self.ghost_x) * min(1.0, dt * 18)
        elif self.state == "ai":
            self.update_ai(dt)
        elif self.state == "falling":
            self.update_fall(dt)
        elif self.state == "over":
            self.update_over(dt)

    def update_ai(self, dt):
        """Let the computer's disc hover over the columns it considers."""
        self.ai_since += dt
        self.ai_hover_t -= dt
        look = self.engine.current_col
        if self.ai_hover_t <= 0 and look is not None:
            self.ai_hover = look
            self.ai_hover_t = random.uniform(0.18, 0.32)
        self.ghost_x += (col_x(self.ai_hover) - self.ghost_x) * min(
            1.0, dt * 9)
        minimum = {"easy": 0.6, "medium": 0.8, "hard": 0.9,
                   "master": 0.4}[self.level]
        result = self.ai_result
        if result is not None and self.ai_since >= minimum:
            self.ai_hover = result.col
            if abs(self.ghost_x - col_x(result.col)) < 6:
                self.forced = result.moves_to_win(len(self.game.history))
                self.drop(result.col)
        elif (result is None and self.ai_thread is not None
              and not self.ai_thread.is_alive() and self.ai_since > 0.3):
            self.drop(random.choice(self.game.legal_moves()))

    def update_fall(self, dt):
        """Gravity, bounces and the landing."""
        f = self.falling
        f.vy += GRAVITY * dt
        f.y += f.vy * dt
        if f.y >= f.target:
            f.y = f.target
            pan = (f.col - 3) / 3.5
            if f.impacts == 0:
                speed = f.vy
                name = ("disc_land_board" if f.row == ROWS - 1
                        else "disc_land_disc")
                self.app.audio.play(name, min(1.0, 0.35 + speed / 2200), pan)
                self.shake = min(7.0, speed / 380)
                self.ring(f)
            elif f.vy > 260:
                self.app.audio.play("disc_bounce", 0.45, pan)
            f.impacts += 1
            if f.vy > 260:
                f.vy = -f.vy * 0.2
            else:
                self.land(f)

    def ring(self, f):
        """A quick flash ring where a disc lands."""
        self.particles.append({"kind": "ring", "x": col_x(f.col),
                               "y": f.target, "t": 0.0,
                               "color": PIECE[f.player]["light"]})

    def land(self, f):
        """The disc has come to rest: update the rules and check."""
        self.falling = None
        self.game.play(f.col)
        self.last = (f.row, f.col)
        if self.game.over:
            self.finish()
        else:
            self.begin_turn()

    def finish(self):
        """Start the end-of-game sequence."""
        self.state = "over"
        self.end_t = 0.0
        winner = self.game.winner
        if winner:
            self.score[winner] += 1
        if self.level is not None:
            result = ("draw" if not winner else
                      "win" if winner == PLAYER_ONE else "loss")
            self.app.stats.record(self.level, result)
        self.card_menu = Menu([
            Button("Yenidən oyna", (640, 520), self.restart, size=(260, 54)),
            Button("Menyu", (640, 584), self.leave, size=(200, 46),
                   style="ghost"),
        ])

    def update_over(self, dt):
        """Timeline of the win effects and the result card."""
        prev = self.end_t
        self.end_t += dt
        cells = self.game.win_cells
        for i, (row, col) in enumerate(cells):
            at = 0.15 + i * 0.09
            if prev < at <= self.end_t:
                self.app.audio.play("win_tick", 0.5 + 0.12 * i,
                                    (col - 3) / 3.5)
        if prev < 0.75 <= self.end_t:
            winner = self.game.winner
            if not winner:
                self.app.audio.play("jingle_draw")
            elif self.is_ai(winner):
                self.app.audio.play("jingle_lose")
            else:
                self.app.audio.play("jingle_win")
                self.confetti(PIECE[winner])
            self.app.audio.duck_music()
        if self.card_menu is not None and self.end_t > 1.7:
            self.card_menu.update(dt, self.app)

    def confetti(self, colors):
        """Two confetti bursts from the bottom corners."""
        palette = [colors["base"], colors["light"], (255, 255, 255),
                   (120, 170, 255), (255, 170, 200)]
        for i in range(180):
            side = 1 if i % 2 else -1
            speed = random.uniform(700, 1250)
            ang = math.radians(random.uniform(60, 84))
            self.particles.append({
                "kind": "confetti", "x": 640 - side * 660, "y": H + 10,
                "vx": side * speed * math.cos(ang),
                "vy": -speed * math.sin(ang), "t": 0.0,
                "rot": random.uniform(0, 6.3), "spin": random.uniform(-9, 9),
                "flip": random.uniform(0, 6.3),
                "w": random.uniform(6, 10), "h": random.uniform(10, 16),
                "color": random.choice(palette),
                "fall": random.uniform(130, 240),
                "phase": random.uniform(0, 6.3)})

    def update_particles(self, dt):
        """Move confetti and rings."""
        alive = []
        for p in self.particles:
            p["t"] += dt
            if p["kind"] == "ring":
                if p["t"] < 0.35:
                    alive.append(p)
                continue
            p["vy"] = min(p["vy"] + 1400 * dt, p["fall"])
            p["vx"] *= math.exp(-0.9 * dt)
            sway = math.sin(p["phase"] + p["t"] * 3) * 50 if p["vy"] > 0 \
                else 0
            p["x"] += (p["vx"] + sway) * dt
            p["y"] += p["vy"] * dt
            p["rot"] += p["spin"] * dt
            p["flip"] += 9 * dt
            if p["y"] < H + 30 and p["t"] < 8:
                alive.append(p)
        self.particles = alive

    def update_clearing(self, dt):
        """Discs from the previous round falling out of the board."""
        alive = []
        for d in self.clearing:
            d["delay"] -= dt
            if d["delay"] <= 0:
                d["vy"] += GRAVITY * 0.8 * dt
                d["y"] += d["vy"] * dt
            if d["y"] < H + 60:
                alive.append(d)
        self.clearing = alive

    # ------------------------------------------------------------ draw

    def draw(self, screen):
        """Draw everything."""
        a = self.app.assets
        ox = random.uniform(-1, 1) * self.shake
        oy = random.uniform(-1, 1) * self.shake
        screen.blit(a.bg, (0, 0))
        self.draw_panels(screen)
        board_rect = pygame.Rect(BX + PAD - 4 + ox, BY + PAD - 4 + oy,
                                 COLS * CELL + 8, ROWS * CELL + 8)
        pygame.draw.rect(screen, (7, 11, 26), board_rect,
                         border_radius=10)
        if self.state == "turn":
            hl = pygame.Rect(BX + PAD + self.selected * CELL + ox,
                             BY + PAD + oy, CELL, ROWS * CELL)
            pygame.draw.rect(screen, (20, 32, 70), hl, border_radius=8)

        winners = set(self.game.win_cells)
        for row in range(ROWS):
            for col in range(COLS):
                p = self.game.grid[row][col]
                if p == EMPTY:
                    continue
                img = a.discs[p]
                rect = img.get_rect(center=(col_x(col) + ox,
                                            row_y(row) + oy))
                screen.blit(img, rect)
                if self.state == "over" and winners and (row, col) \
                        not in winners:
                    a.dim.set_alpha(int(255 * ease_out(self.end_t / 0.5)))
                    screen.blit(a.dim, rect)
        for d in self.clearing:
            img = a.discs[d["p"]]
            screen.blit(img, img.get_rect(center=(d["x"], d["y"])))
        if self.falling is not None:
            f = self.falling
            img = a.discs[f.player]
            screen.blit(img, img.get_rect(center=(col_x(f.col) + ox,
                                                  f.y + oy)))

        screen.blit(a.board, (BX + ox, BY + oy))
        self.draw_marks(screen, ox, oy)
        self.draw_ghost(screen)
        self.draw_win(screen)
        self.draw_particles(screen)
        self.draw_hud(screen)
        if self.state == "over" and self.end_t > 1.7:
            self.draw_card(screen)
        if self.paused:
            self.draw_pause(screen)

    def draw_marks(self, screen, ox, oy):
        """Last-move dot and the landing rings."""
        if self.last and self.state != "over":
            row, col = self.last
            if self.game.grid[row][col] != EMPTY:
                pygame.draw.circle(screen, (255, 255, 255),
                                   (col_x(col) + ox, row_y(row) + oy), 5)
        for p in self.particles:
            if p["kind"] == "ring":
                t = p["t"] / 0.35
                r = int(HOLE_R + 4 + 16 * ease_out(t))
                surf = pygame.Surface((r * 2 + 6, r * 2 + 6),
                                      pygame.SRCALPHA)
                pygame.draw.circle(surf, (*p["color"], int(200 * (1 - t))),
                                   (r + 3, r + 3), r, 3)
                screen.blit(surf, surf.get_rect(center=(p["x"] + ox,
                                                        p["y"] + oy)))

    def draw_ghost(self, screen):
        """The disc waiting above the board, and the hint arrow."""
        a = self.app.assets
        if self.state in ("turn", "ai"):
            p = self.game.current
            bob = math.sin(self.time * 3) * 3
            sh = a.shadow
            screen.blit(sh, sh.get_rect(center=(self.ghost_x,
                                                GHOST_Y + 30)))
            img = a.discs[p]
            screen.blit(img, img.get_rect(center=(self.ghost_x,
                                                  GHOST_Y + bob)))
        if self.hint_col is not None and self.state == "turn":
            pulse = 0.5 + 0.5 * math.sin(self.hint_t * 6)
            x = col_x(self.hint_col)
            g = a.white_glow
            screen.blit(g, g.get_rect(center=(x, BY + PAD + 20)),
                        special_flags=pygame.BLEND_ADD)
            pts = [(x - 14, BY - 6 - 8 * pulse), (x + 14, BY - 6 - 8 * pulse),
                   (x, BY + 10 - 8 * pulse)]
            pygame.draw.polygon(screen, (255, 255, 255), pts)

    def draw_win(self, screen):
        """Glows and the line through the winning discs."""
        if self.state != "over" or not self.game.win_cells:
            return
        a = self.app.assets
        cells = self.game.win_cells
        winner = self.game.winner
        pulse = 0.75 + 0.25 * math.sin(self.end_t * 5)
        for i, (row, col) in enumerate(cells):
            if self.end_t >= 0.15 + i * 0.09:
                g = a.glows[winner]
                g.set_alpha(int(255 * pulse))
                screen.blit(g, g.get_rect(center=(col_x(col), row_y(row))),
                            special_flags=pygame.BLEND_ADD)
        t = ease_out((self.end_t - 0.5) / 0.3)
        if t > 0:
            (r0, c0), (r1, c1) = cells[0], cells[-1]
            sx, sy = col_x(c0), row_y(r0)
            ex = sx + (col_x(c1) - sx) * t
            ey = sy + (row_y(r1) - sy) * t
            pygame.draw.line(screen, (8, 12, 30), (sx, sy), (ex, ey), 16)
            pygame.draw.line(screen, (255, 255, 255), (sx, sy), (ex, ey), 9)
            for x, y in ((sx, sy), (ex, ey)):
                pygame.draw.circle(screen, (255, 255, 255), (x, y), 5)

    def draw_particles(self, screen):
        """Confetti on top of everything."""
        for p in self.particles:
            if p["kind"] != "confetti":
                continue
            hw = p["w"] / 2
            hh = p["h"] / 2 * abs(math.cos(p["flip"])) + 0.6
            ca, sa = math.cos(p["rot"]), math.sin(p["rot"])
            pts = [(p["x"] + dx * ca - dy * sa, p["y"] + dx * sa + dy * ca)
                   for dx, dy in ((-hw, -hh), (hw, -hh), (hw, hh),
                                  (-hw, hh))]
            pygame.draw.polygon(screen, p["color"], pts)

    def draw_panels(self, screen):
        """Player cards on both sides of the board."""
        a = self.app.assets
        for player, x in ((PLAYER_ONE, 40), (PLAYER_TWO, W - 290)):
            y = 250
            active = (self.state in ("turn", "ai", "falling")
                      and self.game.current == player)
            if active:
                g = a.glows[player]
                g.set_alpha(110)
                screen.blit(g, g.get_rect(center=(x + 125, y + 70)),
                            special_flags=pygame.BLEND_ADD)
            screen.blit(a.panel, (x, y))
            if active:
                pygame.draw.rect(screen, PIECE[player]["base"],
                                 (x + 30, y, 190, 3), border_radius=2)
            img = a.small[player]
            screen.blit(img, img.get_rect(center=(x + 125, y + 62)))
            n = a.text("h2", self.name(player))
            screen.blit(n, n.get_rect(center=(x + 125, y + 118)))
            if self.is_ai(player):
                role = f"Səviyyə: {LEVEL_NAMES[self.level]}"
            elif self.level is None:
                role = "Oyunçu 1" if player == PLAYER_ONE else "Oyunçu 2"
            else:
                role = "Oyunçu"
            r = a.text("small", role, MUTED)
            screen.blit(r, r.get_rect(center=(x + 125, y + 146)))
            s = a.text("score", str(self.score[player]))
            screen.blit(s, s.get_rect(center=(x + 125, y + 205)))
            q = a.text("small", "qələbə", MUTED)
            screen.blit(q, q.get_rect(center=(x + 125, y + 244)))
            status = ""
            if active:
                if self.is_ai(player):
                    dots = "." * (1 + int(self.time * 3) % 3)
                    status = "Düşünür" + dots
                elif self.level is not None:
                    status = "Sənin növbən"
                else:
                    status = "Növbə səndədir"
            if status:
                st = a.text("body", status, PIECE[player]["ui"])
                screen.blit(st, st.get_rect(center=(x + 125, y + 290)))
            if self.is_ai(player) and self.forced and self.state != "over":
                f = a.text("small", f"Qələbəni görür: {self.forced} gediş",
                           (255, 150, 140))
                screen.blit(f, f.get_rect(center=(x + 125, y + 360)))

    def draw_hud(self, screen):
        """Top title, the bottom bar and messages."""
        a = self.app.assets
        mode = ("İki oyunçu" if self.level is None else
                f"Kompüterə qarşı · {LEVEL_NAMES[self.level]}")
        t = a.text("body", mode, MUTED)
        screen.blit(t, t.get_rect(center=(640, 34)))
        secs = int(self.elapsed)
        info = a.text("small", f"Gediş {len(self.game.history)}   ·   "
                      f"{secs // 60:02d}:{secs % 60:02d}", (110, 124, 170))
        screen.blit(info, info.get_rect(center=(640, 60)))
        labels = ("Geri al  U", "İpucu  H", "Fasilə  Esc")
        mouse = self.app.mouse()
        for (rect, _), label in zip(self.hud_buttons(), labels):
            hot = rect.collidepoint(mouse)
            pygame.draw.rect(screen, (40, 60, 120) if hot else (20, 30, 66),
                             rect, border_radius=18)
            pygame.draw.rect(screen, (58, 74, 122), rect, 1,
                             border_radius=18)
            s = a.text("small", label, TEXT if hot else MUTED)
            screen.blit(s, s.get_rect(center=rect.center))
        if self.message_t > 0:
            m = a.text("body", self.message, (255, 160, 150))
            m.set_alpha(int(255 * min(1.0, self.message_t * 2)))
            screen.blit(m, m.get_rect(center=(640, BY + BOARD_H + 22)))

    def draw_card(self, screen):
        """The result card."""
        a = self.app.assets
        t = ease_out((self.end_t - 1.7) / 0.4)
        shade = pygame.Surface((W, H), pygame.SRCALPHA)
        shade.fill((3, 6, 16, int(120 * t)))
        screen.blit(shade, (0, 0))
        y = 470 + (1 - t) * 60
        card = a.card
        screen.blit(card, card.get_rect(center=(640, y)))
        winner = self.game.winner
        if not winner:
            title, color = "Heç-heçə", TEXT
        elif self.level is None:
            title, color = f"{self.name(winner)} qalib gəldi!", \
                PIECE[winner]["ui"]
        elif winner == PLAYER_ONE:
            title, color = "Qələbə!", PIECE[winner]["ui"]
        else:
            title, color = "Məğlubiyyət", (200, 210, 240)
        s = a.text("h1", title, color)
        screen.blit(s, s.get_rect(center=(640, y - 82)))
        secs = int(self.elapsed)
        sub = a.text("body", f"{len(self.game.history)} gediş · "
                     f"{secs // 60:02d}:{secs % 60:02d}", MUTED)
        screen.blit(sub, sub.get_rect(center=(640, y - 38)))
        for b, offset in zip(self.card_menu.buttons, (20, 82)):
            b.rect.centery = int(y + offset)
        self.card_menu.draw(screen, a)

    def draw_pause(self, screen):
        """The pause overlay with a blurred background."""
        a = self.app.assets
        if self.pause_bg is None:
            self.pause_bg = pygame.transform.gaussian_blur(screen, 8)
            shade = pygame.Surface((W, H), pygame.SRCALPHA)
            shade.fill((3, 6, 16, 140))
            self.pause_bg.blit(shade, (0, 0))
        screen.blit(self.pause_bg, (0, 0))
        t = a.text("h1", "Fasilə")
        screen.blit(t, t.get_rect(center=(640, 270)))
        self.pause_menu.draw(screen, a)


# ==================================================================== app


class App:
    """Window, main loop and global keys."""

    def __init__(self, headless=False):
        """Open the window and load everything."""
        pygame.mixer.pre_init(44100, -16, 2, 512)
        pygame.init()
        flags = 0 if headless else pygame.SCALED | pygame.RESIZABLE
        self.screen = pygame.display.set_mode((W, H), flags, vsync=0)
        pygame.display.set_caption("Connect Four")
        self.assets = Assets()
        icon = pygame.Surface((64, 64), pygame.SRCALPHA)
        icon.blit(pygame.transform.smoothscale(
            self.assets.discs[PLAYER_ONE], (64, 64)), (0, 0))
        pygame.display.set_icon(icon)
        self.audio = Audio(resource("sfx"), resource("music"))
        self.stats = Stats()
        self.clock = pygame.time.Clock()
        self.running = True
        self.scene = MenuScene(self)

    def mouse(self):
        """Mouse position in game coordinates."""
        return pygame.mouse.get_pos()

    def start_game(self, level):
        """Begin a match (level None = two players)."""
        self.audio.play("ui_confirm")
        self.scene = GameScene(self, level)

    def quit(self):
        """Close the game."""
        self.running = False

    def screenshot(self):
        """Save the screen to ~/Pictures."""
        folder = Path.home() / "Pictures"
        folder.mkdir(exist_ok=True)
        name = time.strftime("ConnectFour-%Y%m%d-%H%M%S.png")
        pygame.image.save(self.screen, str(folder / name))
        self.audio.play("screenshot")

    def handle(self, event):
        """Global keys, then the scene."""
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.WINDOWFOCUSLOST:
            self.audio.set_focus(False)
        elif event.type == pygame.WINDOWFOCUSGAINED:
            self.audio.set_focus(True)
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
            pygame.display.toggle_fullscreen()
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_F12:
            self.screenshot()
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_m:
            self.audio.toggle_mute()
        else:
            self.scene.event(event)

    def frame(self, dt):
        """Update and draw one frame."""
        self.scene.update(dt)
        self.audio.update(dt)
        self.scene.draw(self.screen)

    def run(self):
        """Main loop."""
        while self.running:
            dt = min(self.clock.tick(120) / 1000.0, 1 / 20)
            for event in pygame.event.get():
                self.handle(event)
            self.frame(dt)
            pygame.display.flip()
        if isinstance(self.scene, GameScene):
            self.scene.cancel_ai()
        pygame.quit()


def main():
    """Entry point."""
    App().run()
