import curses
import unittest

from console_ui import handle_key
from game import Game

TWO_ROWS = ["######", "#1...#", "######", "#2...#", "######"]


class TestHandleKey(unittest.TestCase):
    def _positions_after(self, key):
        game = Game(TWO_ROWS)
        start = [p.pos for p in game.players]
        handle_key(game, key)
        game.step()
        return start, [p.pos for p in game.players]

    def test_wasd_moves_only_player_two(self):
        # 'd', Caps Lock 'D', and Hebrew-layout 'ג' are the same physical key.
        for key in ("d", "D", "ג"):
            with self.subTest(key=key):
                start, end = self._positions_after(key)
                self.assertEqual(end[0], start[0])
                self.assertEqual(end[1], (start[1][0], start[1][1] + 1))

    def test_all_player_two_keys_are_bound(self):
        game = Game(TWO_ROWS)
        for key in "wWasAdDsS'שדג":
            with self.subTest(key=key):
                game.players[1].next_direction = None
                handle_key(game, key)
                self.assertIsNotNone(game.players[1].next_direction)
                self.assertIsNone(game.players[0].next_direction)

    def test_arrow_moves_only_player_one(self):
        start, end = self._positions_after(curses.KEY_RIGHT)
        self.assertEqual(end[0], (start[0][0], start[0][1] + 1))
        self.assertEqual(end[1], start[1])

    def test_q_quits(self):
        self.assertTrue(handle_key(Game(TWO_ROWS), "q"))
        self.assertFalse(handle_key(Game(TWO_ROWS), "d"))


if __name__ == "__main__":
    unittest.main()
