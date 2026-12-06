"""Save and load games as JSON. No display code here (no curses / tkinter)."""

import json
import os
import tempfile

from game import Game

DEFAULT_SAVE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "savegame.json")


class SaveError(Exception):
    """Saving or loading failed; the message is meant to be shown to the player."""


def save_game(game, path=DEFAULT_SAVE_PATH):
    """Write the game atomically: a temp file in the same folder, then os.replace."""
    directory = os.path.dirname(os.path.abspath(path))
    fd, temp_path = tempfile.mkstemp(dir=directory, prefix=".savegame-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(game.to_dict(), f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp_path, path)
    except Exception as e:
        try:
            os.remove(temp_path)
        except OSError:
            pass
        raise SaveError(f"Could not save game: {e}") from e


def load_game(path=DEFAULT_SAVE_PATH):
    """Read a saved game. Raises SaveError if the file is missing or damaged."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        raise SaveError("No saved game found.") from None
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        raise SaveError(f"Save file is damaged and cannot be read ({e}).") from e
    if not isinstance(data, dict):
        raise SaveError("Save file is damaged: unexpected content.")
    try:
        return Game.from_dict(data)
    except ValueError as e:
        raise SaveError(f"Save file is damaged: {e}") from e
