"""Pacman game state and rules. No display code here (no curses / tkinter)."""

import random

from rules import PACMAN_COLORS, should_change_color

# Legend: '#' wall, '.' dot, 'P' Pacman start, 'G' ghost start (no dots on start tiles).
MAZE = [
    "#####################",
    "#.......#...#.......#",
    "#.#####.#.#.#.#####.#",
    "#.#.......#.......#.#",
    "#.#.###.#####.###.#.#",
    "#.....#...G...#.....#",
    "###.#.#.#####.#.#.###",
    "#...#.....#.....#...#",
    "#.#####.#.#.#.#####.#",
    "#.......#...#.......#",
    "#.###.###.#.###.###.#",
    "#...#.....P.....#...#",
    "###.#.###.#.###.#.###",
    "#.....#...#...#.....#",
    "#.###.#.#####.#.###.#",
    "#.G.#.....#.....#.G.#",
    "#.#.#####.#.#####.#.#",
    "#.#.......#.......#.#",
    "#.#.#####.#.#####.#.#",
    "#...................#",
    "#####################",
]

WALL = "#"
UP = (-1, 0)
DOWN = (1, 0)
LEFT = (0, -1)
RIGHT = (0, 1)
DIRECTIONS = (UP, DOWN, LEFT, RIGHT)


def _add(pos, direction):
    return (pos[0] + direction[0], pos[1] + direction[1])


def _reverse(direction):
    return (-direction[0], -direction[1])


class Ghost:
    def __init__(self, pos):
        self.pos = pos
        self.direction = None


class Game:
    def __init__(self, maze=None, seed=None, ghost_move_every=2):
        maze = MAZE if maze is None else maze
        self.height = len(maze)
        self.width = max(len(row) for row in maze)
        self.walls = set()
        self.dots = set()
        self.pacman = None
        self.ghosts = []
        for r, row in enumerate(maze):
            for c, ch in enumerate(row):
                if ch == WALL:
                    self.walls.add((r, c))
                elif ch == ".":
                    self.dots.add((r, c))
                elif ch == "P":
                    self.pacman = (r, c)
                elif ch == "G":
                    self.ghosts.append(Ghost((r, c)))
        if self.pacman is None:
            raise ValueError("maze has no Pacman start 'P'")
        self.direction = None
        self.next_direction = None
        self.dots_eaten = 0
        self.color_index = 0
        self.frame = 0
        self.ghost_move_every = ghost_move_every
        self.rng = random.Random(seed)
        self.over = False
        self.won = False

    @property
    def pacman_color(self):
        return PACMAN_COLORS[self.color_index]

    def is_open(self, pos):
        r, c = pos
        return 0 <= r < self.height and 0 <= c < self.width and pos not in self.walls

    def set_direction(self, direction):
        """Request a direction; it is applied as soon as it is not blocked."""
        self.next_direction = direction

    def step(self):
        """Advance the game by one frame."""
        if self.over:
            return
        self.frame += 1

        old_pacman = self.pacman
        self._move_pacman()

        old_ghosts = [g.pos for g in self.ghosts]
        if self.frame % self.ghost_move_every == 0:
            for ghost in self.ghosts:
                self._move_ghost(ghost)

        if self._collided(old_pacman, old_ghosts):
            self.over = True
            self.won = False
            return

        if not self.dots:
            self.over = True
            self.won = True

    def _move_pacman(self):
        if self.next_direction and self.is_open(_add(self.pacman, self.next_direction)):
            self.direction = self.next_direction
            self.next_direction = None
        if self.direction and self.is_open(_add(self.pacman, self.direction)):
            self.pacman = _add(self.pacman, self.direction)
        if self.pacman in self.dots:
            self.dots.remove(self.pacman)
            self.dots_eaten += 1
            if should_change_color(self.dots_eaten):
                self.color_index = (self.color_index + 1) % len(PACMAN_COLORS)

    def _move_ghost(self, ghost):
        options = [d for d in DIRECTIONS if self.is_open(_add(ghost.pos, d))]
        if not options:
            return
        if ghost.direction is not None and len(options) > 1:
            back = _reverse(ghost.direction)
            options = [d for d in options if d != back]
        ghost.direction = self.rng.choice(options)
        ghost.pos = _add(ghost.pos, ghost.direction)

    def _collided(self, old_pacman, old_ghosts):
        for ghost, old_pos in zip(self.ghosts, old_ghosts):
            if ghost.pos == self.pacman:
                return True
            # Swapped tiles in the same step: they passed through each other.
            if ghost.pos == old_pacman and old_pos == self.pacman:
                return True
        return False
