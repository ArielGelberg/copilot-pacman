import curses
import unittest

from console_ui import end_screen_lines, handle_key, status_text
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

    def test_keys_of_out_player_are_ignored(self):
        game = Game(TWO_ROWS)
        game.players[1].out = True
        handle_key(game, "d")
        self.assertIsNone(game.players[1].next_direction)

    def test_q_quits(self):
        self.assertTrue(handle_key(Game(TWO_ROWS), "q"))
        self.assertFalse(handle_key(Game(TWO_ROWS), "d"))


class TestScreens(unittest.TestCase):
    def test_status_shows_out_with_counter(self):
        game = Game(TWO_ROWS)
        game.players[0].dots_eaten = 4
        game.players[0].out = True
        self.assertEqual(status_text(game), "P1: 4 OUT  P2: 0 green")

    def test_end_screen_shows_reason_scores_and_winner(self):
        game = Game(TWO_ROWS)
        game.players[0].dots_eaten = 2
        game.players[1].dots_eaten = 5
        game.over, game.end_reason = True, "All dots eaten"
        lines = end_screen_lines(game)
        self.assertIn("All dots eaten", lines)
        self.assertIn("P1: 2 dots", lines)
        self.assertIn("P2: 5 dots", lines)
        self.assertIn("Winner: P2", lines)

    def test_end_screen_shows_tie(self):
        game = Game(TWO_ROWS)
        game.over, game.end_reason = True, "All players out"
        self.assertIn("Tie!", end_screen_lines(game))


if __name__ == "__main__":
    unittest.main()
