"""Pacman game state and rules. No display code here (no curses / tkinter)."""

import random

from rules import PACMAN_COLORS, PLAYER_START_COLORS, should_change_color, winner

# Legend: '#' wall, '.' dot, '1'/'2' player starts, 'G' ghost start (no dots on start tiles).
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
    "#...#.....1.....#...#",
    "###.#.###.#.###.#.###",
    "#.....#...#...#.....#",
    "#.###.#.#####.#.###.#",
    "#.G.#.....#.....#.G.#",
    "#.#.#####.#.#####.#.#",
    "#.#.......#.......#.#",
    "#.#.#####.#.#####.#.#",
    "#.........2.........#",
    "#####################",
]

WALL = "#"
UP = (-1, 0)
DOWN = (1, 0)
LEFT = (0, -1)
RIGHT = (0, 1)
DIRECTIONS = (UP, DOWN, LEFT, RIGHT)

END_ALL_OUT = "All players out"
END_NO_DOTS = "All dots eaten"


def _add(pos, direction):
    return (pos[0] + direction[0], pos[1] + direction[1])


def _reverse(direction):
    return (-direction[0], -direction[1])


class Player:
    def __init__(self, pos, color):
        self.pos = pos
        self.direction = None
        self.next_direction = None
        self.dots_eaten = 0
        self.color_index = PACMAN_COLORS.index(color)
        self.out = False

    @property
    def color(self):
        return PACMAN_COLORS[self.color_index]

    def eat_dot(self):
        self.dots_eaten += 1
        if should_change_color(self.dots_eaten):
            self.color_index = (self.color_index + 1) % len(PACMAN_COLORS)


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
        self.ghosts = []
        starts = {}
        for r, row in enumerate(maze):
            for c, ch in enumerate(row):
                if ch == WALL:
                    self.walls.add((r, c))
                elif ch == ".":
                    self.dots.add((r, c))
                elif ch in "12":
                    starts[int(ch)] = (r, c)
                elif ch == "G":
                    self.ghosts.append(Ghost((r, c)))
        if 1 not in starts:
            raise ValueError("maze has no player 1 start '1'")
        self.players = [
            Player(starts[n], PLAYER_START_COLORS[n - 1]) for n in sorted(starts)
        ]
        self.frame = 0
        self.ghost_move_every = ghost_move_every
        self.rng = random.Random(seed)
        self.over = False
        self.end_reason = None

    def is_open(self, pos):
        r, c = pos
        return 0 <= r < self.height and 0 <= c < self.width and pos not in self.walls

    def set_direction(self, player_index, direction):
        """Request a direction; it is applied as soon as it is not blocked."""
        player = self.players[player_index]
        if not player.out:
            player.next_direction = direction

    @property
    def active_players(self):
        return [p for p in self.players if not p.out]

    @property
    def winner(self):
        """Index of the player with the most dots, or None on a tie."""
        return winner([p.dots_eaten for p in self.players])

    def step(self):
        """Advance the game by one frame."""
        if self.over:
            return
        self.frame += 1

        active = self.active_players
        old_players = [p.pos for p in active]
        for player in active:
            self._move_player(player)
        # Dots are awarded in player order, so on a tie player 1 gets the dot.
        for player in active:
            if player.pos in self.dots:
                self.dots.remove(player.pos)
                player.eat_dot()

        old_ghosts = [g.pos for g in self.ghosts]
        if self.frame % self.ghost_move_every == 0:
            for ghost in self.ghosts:
                self._move_ghost(ghost)

        for player, old_pos in zip(active, old_players):
            if self._caught(player, old_pos, old_ghosts):
                player.out = True

        # If the last players are caught in the frame that empties the maze, report the catch.
        if not self.active_players:
            self.over = True
            self.end_reason = END_ALL_OUT
        elif not self.dots:
            self.over = True
            self.end_reason = END_NO_DOTS

    def _move_player(self, player):
        if player.next_direction and self.is_open(_add(player.pos, player.next_direction)):
            player.direction = player.next_direction
            player.next_direction = None
        if player.direction and self.is_open(_add(player.pos, player.direction)):
            player.pos = _add(player.pos, player.direction)

    def _move_ghost(self, ghost):
        options = [d for d in DIRECTIONS if self.is_open(_add(ghost.pos, d))]
        if not options:
            return
        if ghost.direction is not None and len(options) > 1:
            back = _reverse(ghost.direction)
            options = [d for d in options if d != back]
        ghost.direction = self.rng.choice(options)
        ghost.pos = _add(ghost.pos, ghost.direction)

    def _caught(self, player, old_pos, old_ghosts):
        for ghost, old_ghost in zip(self.ghosts, old_ghosts):
            if ghost.pos == player.pos:
                return True
            # Swapped tiles in the same step: they passed through each other.
            if ghost.pos == old_pos and old_ghost == player.pos:
                return True
        return False
