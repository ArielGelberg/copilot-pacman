"""Curses front end: drawing and keyboard input."""

import curses
import time

from game import DOWN, LEFT, RIGHT, UP, Game
from rules import PACMAN_COLORS

FPS = 8
FRAME_TIME = 1.0 / FPS

KEY_DIRECTIONS = {
    curses.KEY_UP: UP,
    curses.KEY_DOWN: DOWN,
    curses.KEY_LEFT: LEFT,
    curses.KEY_RIGHT: RIGHT,
}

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

    status = f"Dots eaten: {game.dots_eaten}  Color: {game.pacman_color}"
    _put(stdscr, 0, 0, status[: cols - 1])
    ghost_cells = {g.pos for g in game.ghosts}
    for r in range(game.height):
        line = []
        for c in range(game.width):
            pos = (r, c)
            if pos == game.pacman:
                line.append("C")
            elif pos in ghost_cells:
                line.append("G")
            elif pos in game.walls:
                line.append("#")
            elif pos in game.dots:
                line.append(".")
            else:
                line.append(" ")
        _put(stdscr, r + 1, 0, "".join(line))
    pr, pc = game.pacman
    _put(stdscr, pr + 1, pc, "C", color_attrs.get(game.pacman_color, 0))

    if game.over:
        msg = "You win!" if game.won else "Game over!"
        _put(stdscr, game.height + 1, 0, f"{msg} Press Q to quit.")
    else:
        _put(stdscr, game.height + 1, 0, "Arrows: move  Q: quit")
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
        key = stdscr.getch()
        while key != -1:
            if key in (ord("q"), ord("Q")):
                return
            if key in KEY_DIRECTIONS:
                game.set_direction(KEY_DIRECTIONS[key])
            # Drain any other pending keys without waiting.
            stdscr.timeout(0)
            key = stdscr.getch()

        now = time.monotonic()
        if now >= next_frame:
            if fits:
                game.step()
            next_frame += FRAME_TIME
            if next_frame < now:
                next_frame = now + FRAME_TIME
