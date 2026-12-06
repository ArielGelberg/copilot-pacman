"""Tkinter front end: Canvas drawing and keyboard input."""

import os
import tkinter as tk
from tkinter import messagebox

from game import DOWN, LEFT, RIGHT, UP, Game
from save_load import DEFAULT_SAVE_PATH, SaveError, load_game, save_game

FPS = 8
FRAME_MS = 1000 // FPS
CELL = 28
BACKGROUND = "black"
WALL_COLOR = "#2848d8"
DOT_COLOR = "white"
GHOST_COLORS = ("red", "pink", "orange")
MESSAGE_MS = 2500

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


# K saves, L loads; also with Caps Lock and on the Hebrew layout (same keys type ל and ך).
SAVE_CHARS = ("k", "K", "ל")
LOAD_CHARS = ("l", "L", "ך")


def key_binding(keysym, char):
    """Map a Tk key event (keysym, char) to (player index, direction), or None."""
    return KEYSYM_BINDINGS.get(keysym) or CHAR_BINDINGS.get(char)


class PacmanApp:
    def __init__(self, root, seed=None, save_path=DEFAULT_SAVE_PATH, ask_resume=True):
        self.root = root
        self.seed = seed
        self.save_path = save_path
        self.after_id = None
        self.message_after_id = None
        root.title("Pacman")
        root.configure(bg=BACKGROUND)

        self.status = tk.Label(
            root, font=("Courier", 14, "bold"), bg=BACKGROUND, fg="white", anchor="w"
        )
        self.status.pack(fill="x", padx=8, pady=4)
        self.canvas = tk.Canvas(root, bg=BACKGROUND, highlightthickness=0)
        self.canvas.pack(padx=8)
        bottom = tk.Frame(root, bg=BACKGROUND)
        bottom.pack(fill="x", padx=8, pady=8)
        tk.Button(bottom, text="Save (K)", command=self.save).pack(side="left")
        tk.Button(bottom, text="Load (L)", command=self.load).pack(side="left", padx=6)
        self.message = tk.Label(
            bottom, bg=BACKGROUND, fg="white", anchor="w", justify="left", wraplength=400
        )
        self.message.pack(side="left", fill="x", expand=True, padx=6)
        self.new_game_button = tk.Button(root, text="New Game", command=self.new_game)

        root.bind("<KeyPress>", self.on_key)
        if ask_resume and os.path.exists(self.save_path) and messagebox.askyesno(
            "Pacman", "A saved game was found. Continue the saved game?", parent=root
        ):
            self.load()
        else:
            self.new_game()

    def new_game(self):
        self.set_game(Game(seed=self.seed))

    def set_game(self, game):
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        self.new_game_button.place_forget()
        self.game = game
        self.canvas.config(width=self.game.width * CELL, height=self.game.height * CELL)
        self.canvas.delete("all")
        for r, c in self.game.walls:
            self.canvas.create_rectangle(
                c * CELL, r * CELL, (c + 1) * CELL, (r + 1) * CELL,
                fill=WALL_COLOR, outline=WALL_COLOR,
            )
        self.draw()
        if game.over:
            self.show_end_screen()
        else:
            self.after_id = self.root.after(FRAME_MS, self.tick)

    def show_message(self, text, ms=MESSAGE_MS):
        if self.message_after_id is not None:
            self.root.after_cancel(self.message_after_id)
        self.message.config(text=text)
        self.message_after_id = self.root.after(ms, lambda: self.message.config(text=""))

    def save(self):
        try:
            save_game(self.game, self.save_path)
        except SaveError as e:
            self.show_message(str(e), ms=MESSAGE_MS * 3)
        else:
            self.show_message("Game saved.")

    def load(self):
        try:
            game = load_game(self.save_path)
        except SaveError as e:
            self.new_game()
            self.show_message(f"{e} Starting a new game.", ms=MESSAGE_MS * 3)
        else:
            self.set_game(game)
            self.show_message("Game loaded.")

    def on_key(self, event):
        if event.char in SAVE_CHARS:
            self.save()
            return
        if event.char in LOAD_CHARS:
            self.load()
            return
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
