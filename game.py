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


def _to_list(value):
    """Tuples (possibly nested) to lists for JSON; None stays None."""
    if isinstance(value, tuple):
        return [_to_list(v) for v in value]
    return value


def _to_tuple(value):
    if isinstance(value, list):
        return tuple(_to_tuple(v) for v in value)
    return value


def _pos(value):
    r, c = value
    return (int(r), int(c))


def _direction(value):
    if value is None:
        return None
    direction = _pos(value)
    if direction not in DIRECTIONS:
        raise ValueError(f"invalid direction {value!r}")
    return direction


def _bool(value):
    if not isinstance(value, bool):
        raise ValueError(f"expected true/false, got {value!r}")
    return value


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

    SAVE_VERSION = 1

    def to_dict(self):
        """Full game state as JSON-friendly data (lists, numbers, strings, None)."""
        return {
            "version": self.SAVE_VERSION,
            "height": self.height,
            "width": self.width,
            "walls": sorted([list(p) for p in self.walls]),
            "dots": sorted([list(p) for p in self.dots]),
            "players": [
                {
                    "pos": list(p.pos),
                    "direction": _to_list(p.direction),
                    "next_direction": _to_list(p.next_direction),
                    "dots_eaten": p.dots_eaten,
                    "color": p.color,
                    "color_index": p.color_index,
                    "out": p.out,
                }
                for p in self.players
            ],
            "ghosts": [
                {"pos": list(g.pos), "direction": _to_list(g.direction)}
                for g in self.ghosts
            ],
            "frame": self.frame,
            "ghost_move_every": self.ghost_move_every,
            "over": self.over,
            "end_reason": self.end_reason,
            # Ghost randomness, so play continues exactly as it would have.
            "rng_state": _to_list(self.rng.getstate()),
        }

    @classmethod
    def from_dict(cls, data):
        """Rebuild a game from to_dict() output. Raises ValueError if the data is invalid."""
        try:
            if data["version"] != cls.SAVE_VERSION:
                raise ValueError(f"unsupported save version {data['version']!r}")
            game = cls.__new__(cls)
            game.height = int(data["height"])
            game.width = int(data["width"])
            game.walls = {_pos(p) for p in data["walls"]}
            game.dots = {_pos(p) for p in data["dots"]}
            game.players = []
            for item in data["players"]:
                index = int(item["color_index"])
                if not 0 <= index < len(PACMAN_COLORS) or PACMAN_COLORS[index] != item["color"]:
                    raise ValueError(f"color {item['color']!r} does not match index {index}")
                player = Player(_pos(item["pos"]), PACMAN_COLORS[index])
                player.direction = _direction(item["direction"])
                player.next_direction = _direction(item["next_direction"])
                player.dots_eaten = int(item["dots_eaten"])
                player.out = _bool(item["out"])
                game.players.append(player)
            if not game.players:
                raise ValueError("save has no players")
            game.ghosts = []
            for item in data["ghosts"]:
                ghost = Ghost(_pos(item["pos"]))
                ghost.direction = _direction(item["direction"])
                game.ghosts.append(ghost)
            game.frame = int(data["frame"])
            game.ghost_move_every = int(data["ghost_move_every"])
            if game.ghost_move_every < 1:
                raise ValueError("ghost_move_every must be at least 1")
            game.over = _bool(data["over"])
            game.end_reason = data["end_reason"]
            if game.end_reason not in (None, END_ALL_OUT, END_NO_DOTS):
                raise ValueError(f"unknown end reason {game.end_reason!r}")
            game.rng = random.Random()
            game.rng.setstate(_to_tuple(data["rng_state"]))
        except (KeyError, TypeError, IndexError) as e:
            raise ValueError(f"invalid save data: {e!r}") from e
        return game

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
