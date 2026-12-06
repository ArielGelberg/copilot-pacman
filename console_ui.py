"""Curses front end: drawing and keyboard input."""

import curses
import time

from game import DOWN, LEFT, RIGHT, UP, Game
from rules import PACMAN_COLORS

FPS = 8
FRAME_TIME = 1.0 / FPS

# key -> (player index, direction). get_wch returns int for special keys, str for characters.
# Player 2 also accepts Caps Lock letters and the Hebrew characters on the same keys.
KEY_BINDINGS = {
    curses.KEY_UP: (0, UP),
    curses.KEY_DOWN: (0, DOWN),
    curses.KEY_LEFT: (0, LEFT),
    curses.KEY_RIGHT: (0, RIGHT),
}
for _chars, _direction in (("wW'", UP), ("aAש", LEFT), ("sSד", DOWN), ("dDג", RIGHT)):
    for _ch in _chars:
        KEY_BINDINGS[_ch] = (1, _direction)

QUIT_KEYS = ("q", "Q")

STATUS_LINES = 2  # score line above the maze, message line below it

CURSES_COLORS = {
    "yellow": curses.COLOR_YELLOW,
    "cyan": curses.COLOR_CYAN,
    "magenta": curses.COLOR_MAGENTA,
    "green": curses.COLOR_GREEN,
}


def _init_colors():
    """Return {color name: curses attribute}; empty if the terminal has no colors."""
    if not curses.has_colors():
        return {}
    curses.start_color()
    background = curses.COLOR_BLACK
    try:
        curses.use_default_colors()
        background = -1
    except curses.error:
        pass
    attrs = {}
    for pair, name in enumerate(PACMAN_COLORS, start=1):
        curses.init_pair(pair, CURSES_COLORS[name], background)
        attrs[name] = curses.color_pair(pair) | curses.A_BOLD
    return attrs


def _put(stdscr, y, x, text, attr=0):
    # Writing to the bottom-right cell raises curses.error even though it succeeds.
    try:
        stdscr.addstr(y, x, text, attr)
    except curses.error:
        pass


def handle_key(game, key):
    """Apply one key from get_wch to the game. Returns True if the key means quit."""
    if key in QUIT_KEYS:
        return True
    binding = KEY_BINDINGS.get(key)
    if binding is not None:
        player_index, direction = binding
        if player_index < len(game.players):
            game.set_direction(player_index, direction)
    return False


def status_text(game):
    parts = []
    for n, p in enumerate(game.players, start=1):
        parts.append(f"P{n}: {p.dots_eaten} {'OUT' if p.out else p.color}")
    return "  ".join(parts)


def end_screen_lines(game):
    lines = ["GAME OVER", game.end_reason, ""]
    for n, p in enumerate(game.players, start=1):
        lines.append(f"P{n}: {p.dots_eaten} dots{' (OUT)' if p.out else ''}")
    lines.append("")
    win = game.winner
    lines.append("Tie!" if win is None else f"Winner: P{win + 1}")
    lines += ["", "Press Q to quit"]
    return lines


def _draw(stdscr, game, color_attrs):
    stdscr.erase()
    rows, cols = stdscr.getmaxyx()
    need_rows = game.height + STATUS_LINES
    need_cols = game.width
    if rows < need_rows or cols < need_cols:
        for i, text in enumerate(("Too small", f"Need {need_cols}x{need_rows}", "Q: quit")):
            if i < rows:
                _put(stdscr, i, 0, text[: max(cols - 1, 0)])
        stdscr.refresh()
        return False

    if game.over:
        for i, text in enumerate(end_screen_lines(game)):
            _put(stdscr, i, 0, text[: cols - 1])
        stdscr.refresh()
        return True

    _put(stdscr, 0, 0, status_text(game)[: cols - 1])
    ghost_cells = {g.pos for g in game.ghosts}
    for r in range(game.height):
        line = []
        for c in range(game.width):
            pos = (r, c)
            if pos in ghost_cells:
                line.append("G")
            elif pos in game.walls:
                line.append("#")
            elif pos in game.dots:
                line.append(".")
            else:
                line.append(" ")
        _put(stdscr, r + 1, 0, "".join(line))
    # Draw player 1 last so it is on top when both share a tile.
    for n, player in reversed(list(enumerate(game.players, start=1))):
        if player.out:
            continue
        pr, pc = player.pos
        _put(stdscr, pr + 1, pc, str(n), color_attrs.get(player.color, 0))

    _put(stdscr, game.height + 1, 0, "P1: arrows  P2: WASD  Q: quit"[: cols - 1])
    stdscr.refresh()
    return True


def run(stdscr, seed=None):
    curses.curs_set(0)
    stdscr.keypad(True)
    color_attrs = _init_colors()
    game = Game(seed=seed)
    next_frame = time.monotonic()

    while True:
        fits = _draw(stdscr, game, color_attrs)

        timeout_ms = max(0, int((next_frame - time.monotonic()) * 1000))
        stdscr.timeout(timeout_ms)
        # Read every pending key so one player's input never swallows the other's.
        while True:
            try:
                key = stdscr.get_wch()
            except curses.error:
                break
            if handle_key(game, key):
                return
            stdscr.timeout(0)

        now = time.monotonic()
        if now >= next_frame:
            if fits:
                game.step()
            next_frame += FRAME_TIME
            if next_frame < now:
                next_frame = now + FRAME_TIME
