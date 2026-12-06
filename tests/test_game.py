import unittest

from game import DOWN, LEFT, RIGHT, Game


class TestGame(unittest.TestCase):
    def test_eating_dot_increments_counter_and_removes_dot(self):
        game = Game(["#####", "#P..#", "#####"])
        game.set_direction(RIGHT)
        game.step()
        self.assertEqual(game.pacman, (1, 2))
        self.assertEqual(game.dots_eaten, 1)
        self.assertNotIn((1, 2), game.dots)

    def test_wall_stops_movement(self):
        game = Game(["#####", "#P..#", "#####"])
        game.set_direction(LEFT)
        game.step()
        self.assertEqual(game.pacman, (1, 1))

    def test_keeps_moving_until_wall(self):
        game = Game(["######", "#P...#", "######"])
        game.set_direction(RIGHT)
        for _ in range(10):
            game.step()
        self.assertEqual(game.pacman, (1, 4))

    def test_blocked_direction_is_buffered_until_junction(self):
        game = Game([
            "#####",
            "#P..#",
            "###.#",
            "#####",
        ])
        game.set_direction(RIGHT)
        game.step()  # (1, 2)
        game.set_direction(DOWN)  # blocked here, should apply at (1, 3)
        game.step()
        self.assertEqual(game.pacman, (1, 3))
        game.step()
        self.assertEqual(game.pacman, (2, 3))

    def test_moving_into_ghost_ends_game(self):
        game = Game(["#####", "#P.G#", "#####"])
        game.ghosts[0].pos = (1, 2)
        game.set_direction(RIGHT)
        game.step()  # frame 1: ghost does not move
        self.assertTrue(game.over)
        self.assertFalse(game.won)

    def test_swapping_tiles_with_ghost_ends_game(self):
        game = Game(["####", "#PG#", "####"], ghost_move_every=1)
        game.set_direction(RIGHT)
        game.step()
        self.assertEqual(game.pacman, (1, 2))
        self.assertEqual(game.ghosts[0].pos, (1, 1))
        self.assertTrue(game.over)
        self.assertFalse(game.won)

    def test_win_when_no_dots_left(self):
        game = Game(["####", "#P.#", "####"])
        game.set_direction(RIGHT)
        game.step()
        self.assertTrue(game.over)
        self.assertTrue(game.won)

    def test_ghosts_are_slower_than_pacman(self):
        game = Game(seed=1)
        start = [g.pos for g in game.ghosts]
        game.step()
        self.assertEqual([g.pos for g in game.ghosts], start)
        game.step()
        self.assertNotEqual([g.pos for g in game.ghosts], start)

    def test_same_seed_gives_same_ghost_moves(self):
        a, b = Game(seed=42), Game(seed=42)
        for _ in range(20):
            a.step()
            b.step()
        self.assertEqual([g.pos for g in a.ghosts], [g.pos for g in b.ghosts])

    def test_color_changes_exactly_twice_after_ten_dots(self):
        game = Game(["##############", "#P...........#", "##############"])
        self.assertEqual(game.pacman_color, "yellow")
        game.set_direction(RIGHT)
        changes = 0
        while game.dots_eaten < 10:
            before = game.pacman_color
            game.step()
            if game.pacman_color != before:
                changes += 1
        # Extra frames (including standing still at 10) must not change it again.
        game.walls.add((1, 12))
        for _ in range(3):
            before = game.pacman_color
            game.step()
            if game.pacman_color != before:
                changes += 1
        self.assertEqual(game.dots_eaten, 10)
        self.assertEqual(changes, 2)
        self.assertNotEqual(game.pacman_color, "yellow")

    def test_default_maze_setup(self):
        game = Game()
        self.assertEqual((game.height, game.width), (21, 21))
        self.assertEqual(len(game.ghosts), 3)
        self.assertNotIn(game.pacman, game.dots)
        for ghost in game.ghosts:
            self.assertNotIn(ghost.pos, game.dots)


if __name__ == "__main__":
    unittest.main()
