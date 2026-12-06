"""Tkinter front end: Canvas drawing and keyboard input."""

import tkinter as tk

from game import DOWN, END_ALL_OUT, LEFT, RIGHT, UP, Game

FPS = 8
FRAME_MS = 1000 // FPS
CELL = 28
BACKGROUND = "black"
WALL_COLOR = "#2848d8"
DOT_COLOR = "white"
GHOST_COLORS = ("red", "pink", "orange")

# Player 1 uses arrow keysyms. Player 2 uses event.char, so Caps Lock and the
# Hebrew layout (' ש ד ג on the W A S D keys) work too.
KEYSYM_BINDINGS = {
    "Up": (0, UP),
    "Down": (0, DOWN),
    "Left": (0, LEFT),
    "Right": (0, RIGHT),
}
CHAR_BINDINGS = {}
for _chars, _direction in (("wW'", UP), ("aAש", LEFT), ("sSד", DOWN), ("dDג", RIGHT)):
    for _ch in _chars:
        CHAR_BINDINGS[_ch] = (1, _direction)


def key_binding(keysym, char):
    """Map a Tk key event (keysym, char) to (player index, direction), or None."""
    return KEYSYM_BINDINGS.get(keysym) or CHAR_BINDINGS.get(char)


class PacmanApp:
    def __init__(self, root, seed=None):
        self.root = root
        self.seed = seed
        self.after_id = None
        root.title("Pacman")
        root.configure(bg=BACKGROUND)

        self.status = tk.Label(
            root, font=("Courier", 14, "bold"), bg=BACKGROUND, fg="white", anchor="w"
        )
        self.status.pack(fill="x", padx=8, pady=4)
        self.canvas = tk.Canvas(root, bg=BACKGROUND, highlightthickness=0)
        self.canvas.pack(padx=8, pady=(0, 8))
        self.new_game_button = tk.Button(root, text="New Game", command=self.new_game)

        root.bind("<KeyPress>", self.on_key)
        self.new_game()

    def new_game(self):
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)
        self.new_game_button.place_forget()
        self.game = Game(seed=self.seed)
        self.canvas.config(width=self.game.width * CELL, height=self.game.height * CELL)
        self.canvas.delete("all")
        for r, c in self.game.walls:
            self.canvas.create_rectangle(
                c * CELL, r * CELL, (c + 1) * CELL, (r + 1) * CELL,
                fill=WALL_COLOR, outline=WALL_COLOR,
            )
        self.draw()
        self.after_id = self.root.after(FRAME_MS, self.tick)

    def on_key(self, event):
        binding = key_binding(event.keysym, event.char)
        if binding is None:
            return
        player_index, direction = binding
        if player_index < len(self.game.players):
            self.game.set_direction(player_index, direction)

    def tick(self):
        self.game.step()
        self.draw()
        if self.game.over:
            self.after_id = None
            self.show_end_screen()
        else:
            self.after_id = self.root.after(FRAME_MS, self.tick)

    def _oval(self, pos, inset, color, tag):
        r, c = pos
        self.canvas.create_oval(
            c * CELL + inset, r * CELL + inset,
            (c + 1) * CELL - inset, (r + 1) * CELL - inset,
            fill=color, outline=color, tags=tag,
        )

    def draw(self):
        game = self.game
        self.canvas.delete("dynamic")
        for pos in game.dots:
            self._oval(pos, CELL * 0.4, DOT_COLOR, "dynamic")
        for i, ghost in enumerate(game.ghosts):
            self._oval(ghost.pos, 3, GHOST_COLORS[i % len(GHOST_COLORS)], "dynamic")
        # Draw player 1 last so it is on top when both share a tile.
        for player in reversed(game.players):
            if not player.out:
                self._oval(player.pos, 2, player.color, "dynamic")
        self.status.config(text="    ".join(
            f"P{n}: {p.dots_eaten} {p.color} {'OUT' if p.out else 'Playing'}"
            for n, p in enumerate(game.players, start=1)
        ))

    def show_end_screen(self):
        game = self.game
        lines = ["GAME OVER", game.end_reason, ""]
        for n, p in enumerate(game.players, start=1):
            lines.append(f"P{n}: {p.dots_eaten} dots{' (OUT)' if p.out else ''}")
        lines.append("")
        win = game.winner
        lines.append("Tie!" if win is None else f"Winner: P{win + 1}")

        width = game.width * CELL
        height = game.height * CELL
        self.canvas.create_rectangle(
            width * 0.1, height * 0.2, width * 0.9, height * 0.8,
            fill=BACKGROUND, outline="white", width=2, tags="dynamic",
        )
        self.canvas.create_text(
            width / 2, height * 0.45, text="\n".join(lines), fill="white",
            font=("Courier", 16, "bold"), justify="center", tags="dynamic",
        )
        self.new_game_button.place(
            in_=self.canvas, relx=0.5, rely=0.72, anchor="center"
        )


def run(seed=None):
    root = tk.Tk()
    PacmanApp(root, seed=seed)
    root.mainloop()


if __name__ == "__main__":
    run()
