import unittest

from game import DOWN, LEFT, RIGHT, Game


class TestGame(unittest.TestCase):
    def test_eating_dot_increments_counter_and_removes_dot(self):
        game = Game(["#####", "#1..#", "#####"])
        game.set_direction(0, RIGHT)
        game.step()
        self.assertEqual(game.players[0].pos, (1, 2))
        self.assertEqual(game.players[0].dots_eaten, 1)
        self.assertNotIn((1, 2), game.dots)

    def test_wall_stops_movement(self):
        game = Game(["#####", "#1..#", "#####"])
        game.set_direction(0, LEFT)
        game.step()
        self.assertEqual(game.players[0].pos, (1, 1))

    def test_keeps_moving_until_wall(self):
        game = Game(["######", "#1...#", "######"])
        game.set_direction(0, RIGHT)
        for _ in range(10):
            game.step()
        self.assertEqual(game.players[0].pos, (1, 4))

    def test_blocked_direction_is_buffered_until_junction(self):
        game = Game([
            "#####",
            "#1..#",
            "###.#",
            "#####",
        ])
        game.set_direction(0, RIGHT)
        game.step()  # (1, 2)
        game.set_direction(0, DOWN)  # blocked here, should apply at (1, 3)
        game.step()
        self.assertEqual(game.players[0].pos, (1, 3))
        game.step()
        self.assertEqual(game.players[0].pos, (2, 3))

    def test_moving_into_ghost_ends_game(self):
        game = Game(["#####", "#1.G#", "#####"])
        game.ghosts[0].pos = (1, 2)
        game.set_direction(0, RIGHT)
        game.step()  # frame 1: ghost does not move
        self.assertTrue(game.over)
        self.assertFalse(game.won)

    def test_swapping_tiles_with_ghost_ends_game(self):
        game = Game(["####", "#1G#", "####"], ghost_move_every=1)
        game.set_direction(0, RIGHT)
        game.step()
        self.assertEqual(game.players[0].pos, (1, 2))
        self.assertEqual(game.ghosts[0].pos, (1, 1))
        self.assertTrue(game.over)
        self.assertFalse(game.won)

    def test_win_when_no_dots_left(self):
        game = Game(["####", "#1.#", "####"])
        game.set_direction(0, RIGHT)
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

    def test_color_changes_five_times_after_twelve_dots(self):
        game = Game(["################", "#1.............#", "################"])
        self.assertEqual(game.players[0].color, "yellow")
        game.set_direction(0, RIGHT)
        changed_at = []
        while game.players[0].dots_eaten < 12:
            before = game.players[0].color
            game.step()
            if game.players[0].color != before:
                changed_at.append(game.players[0].dots_eaten)
        # Standing still at 12 must not change it again.
        game.walls.add((1, 14))
        for _ in range(3):
            before = game.players[0].color
            game.step()
            if game.players[0].color != before:
                changed_at.append(game.players[0].dots_eaten)
        self.assertEqual(game.players[0].dots_eaten, 12)
        self.assertEqual(changed_at, [2, 3, 5, 7, 11])

    def test_default_maze_setup(self):
        game = Game()
        self.assertEqual((game.height, game.width), (21, 21))
        self.assertEqual(len(game.ghosts), 3)
        self.assertEqual(len(game.players), 2)
        self.assertNotEqual(game.players[0].pos, game.players[1].pos)
        self.assertEqual([p.color for p in game.players], ["yellow", "green"])
        for player in game.players:
            self.assertNotIn(player.pos, game.dots)
        for ghost in game.ghosts:
            self.assertNotIn(ghost.pos, game.dots)



TWO_ROWS = ["######", "#1...#", "######", "#2...#", "######"]


class TestTwoPlayers(unittest.TestCase):
    def test_counters_are_separate(self):
        game = Game(TWO_ROWS)
        game.set_direction(1, RIGHT)
        for _ in range(3):
            game.step()
        game.set_direction(0, RIGHT)
        game.step()
        self.assertEqual(game.players[0].dots_eaten, 1)
        self.assertEqual(game.players[1].dots_eaten, 3)

    def test_only_player_two_changes_color_after_eating_three(self):
        game = Game(TWO_ROWS)
        game.set_direction(1, RIGHT)
        for _ in range(3):
            game.step()
        self.assertEqual(game.players[1].dots_eaten, 3)
        self.assertNotEqual(game.players[1].color, "green")
        self.assertEqual(game.players[0].color, "yellow")

    def test_dot_reached_by_both_counts_once_for_player_one(self):
        game = Game(["#######", "#1...2#", "#######"])
        game.set_direction(0, RIGHT)
        game.set_direction(1, LEFT)
        game.step()  # each eats one dot
        game.step()  # both enter (1, 3) together
        self.assertEqual(game.players[0].pos, game.players[1].pos)
        self.assertEqual(game.players[0].dots_eaten, 2)
        self.assertEqual(game.players[1].dots_eaten, 1)
        self.assertNotIn((1, 3), game.dots)

    def test_players_pass_through_each_other(self):
        # The extra dot row keeps the game from ending in a win mid-test.
        game = Game(["######", "#1..2#", "######", "#....#", "######"])
        game.set_direction(0, RIGHT)
        game.set_direction(1, LEFT)
        game.step()
        game.step()
        self.assertEqual(game.players[0].pos, (1, 3))
        self.assertEqual(game.players[1].pos, (1, 2))
        self.assertFalse(game.over)

    def test_ghost_hitting_player_two_ends_game(self):
        game = Game(["#######", "#1#2.G#", "#######"])
        game.set_direction(1, RIGHT)
        game.ghosts[0].pos = (1, 4)
        game.step()
        self.assertTrue(game.over)
        self.assertFalse(game.won)


if __name__ == "__main__":
    unittest.main()
