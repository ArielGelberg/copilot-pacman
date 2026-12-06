import json
import os
import tempfile
import unittest
from unittest import mock

from game import DOWN, LEFT, RIGHT, Game
from save_load import SaveError, load_game, save_game

# Player 1 runs into the ghost on the first frame; player 2 has its own corridor.
MAZE = [
    "#########",
    "#1G.....#",
    "#########",
    "#2......#",
    "#########",
]


class SaveLoadTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = os.path.join(self.tmp.name, "savegame.json")

    def _game_with_player_one_out(self):
        game = Game(MAZE, seed=7)
        game.set_direction(0, RIGHT)
        game.set_direction(1, RIGHT)
        for _ in range(3):
            game.step()
        self.assertTrue(game.players[0].out)
        self.assertFalse(game.players[1].out)
        return game


class TestRoundTrip(SaveLoadTestCase):
    def test_round_trip_is_identical_with_one_player_out(self):
        game = self._game_with_player_one_out()
        save_game(game, self.path)
        loaded = load_game(self.path)
        self.assertEqual(loaded.to_dict(), game.to_dict())

    def test_colors_counters_and_dots_are_kept(self):
        game = self._game_with_player_one_out()
        save_game(game, self.path)
        loaded = load_game(self.path)
        for before, after in zip(game.players, loaded.players):
            self.assertEqual(after.dots_eaten, before.dots_eaten)
            self.assertEqual(after.color, before.color)
            self.assertEqual(after.color_index, before.color_index)
        self.assertEqual(loaded.dots, game.dots)
        self.assertEqual(loaded.players[1].dots_eaten, 3)
        self.assertEqual(loaded.players[1].color, "cyan")  # green -> yellow at 2 -> cyan at 3

    def test_next_color_change_continues_from_saved_color(self):
        game = self._game_with_player_one_out()
        save_game(game, self.path)
        loaded = load_game(self.path)
        loaded.step()  # 4 dots: no change
        self.assertEqual(loaded.players[1].color, "cyan")
        loaded.step()  # 5 dots: prime, next color in the list
        self.assertEqual(loaded.players[1].dots_eaten, 5)
        self.assertEqual(loaded.players[1].color, "magenta")

    def test_loaded_game_plays_on_exactly_like_the_original(self):
        game = Game(seed=11)
        game.set_direction(0, LEFT)
        game.set_direction(1, RIGHT)
        for _ in range(7):
            game.step()
        save_game(game, self.path)
        loaded = load_game(self.path)
        for _ in range(30):
            game.step()
            loaded.step()
        self.assertEqual(loaded.to_dict(), game.to_dict())

    def test_out_player_stays_out_and_does_not_move_after_load(self):
        game = self._game_with_player_one_out()
        save_game(game, self.path)
        loaded = load_game(self.path)
        pos = loaded.players[0].pos
        loaded.set_direction(0, DOWN)
        for _ in range(5):
            loaded.step()
        self.assertTrue(loaded.players[0].out)
        self.assertEqual(loaded.players[0].pos, pos)
        self.assertEqual(loaded.players[0].dots_eaten, 0)

    def test_save_file_is_json_with_version(self):
        save_game(Game(MAZE), self.path)
        with open(self.path, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data["version"], 1)


class TestBadFiles(SaveLoadTestCase):
    def _write(self, text):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(text)

    def test_missing_file_raises_clear_error(self):
        with self.assertRaisesRegex(SaveError, "No saved game"):
            load_game(self.path)

    def test_corrupt_files_raise_save_error_not_crash(self):
        valid = Game(MAZE).to_dict()
        wrong_version = dict(valid, version=99)
        bad_color = json.loads(json.dumps(valid))
        bad_color["players"][0]["color"] = "purple"
        missing_key = dict(valid)
        del missing_key["players"]
        for name, text in [
            ("truncated json", json.dumps(valid)[:40]),
            ("not json", "hello"),
            ("empty", ""),
            ("list", "[1, 2, 3]"),
            ("wrong version", json.dumps(wrong_version)),
            ("bad color", json.dumps(bad_color)),
            ("missing key", json.dumps(missing_key)),
            ("bad position", json.dumps(dict(valid, dots=[["x", 1]]))),
            ("bad rng", json.dumps(dict(valid, rng_state=[1, 2]))),
        ]:
            with self.subTest(name):
                self._write(text)
                with self.assertRaisesRegex(SaveError, "damaged"):
                    load_game(self.path)

    def test_failed_save_keeps_previous_file(self):
        game = Game(MAZE)
        save_game(game, self.path)
        with open(self.path, encoding="utf-8") as f:
            before = f.read()

        def broken_dump(data, f):
            f.write('{"version": 1, "half')
            raise OSError("disk full")

        with mock.patch("save_load.json.dump", broken_dump):
            with self.assertRaises(SaveError):
                save_game(game, self.path)
        with open(self.path, encoding="utf-8") as f:
            self.assertEqual(f.read(), before)
        self.assertEqual(os.listdir(self.tmp.name), ["savegame.json"])


if __name__ == "__main__":
    unittest.main()
