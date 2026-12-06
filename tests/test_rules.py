import unittest

from rules import is_prime, should_change_color, winner


class TestIsPrime(unittest.TestCase):
    def test_zero_to_thirty_matches_hand_written_list(self):
        primes = {2, 3, 5, 7, 11, 13, 17, 19, 23, 29}
        for n in range(31):
            with self.subTest(n=n):
                self.assertEqual(is_prime(n), n in primes)

    def test_zero_and_one_are_not_prime(self):
        self.assertFalse(is_prime(0))
        self.assertFalse(is_prime(1))

    def test_negative_numbers_are_not_prime(self):
        for n in (-1, -2, -7):
            with self.subTest(n=n):
                self.assertFalse(is_prime(n))

    def test_squares_of_primes_are_not_prime(self):
        for n in (4, 9, 25, 49):
            with self.subTest(n=n):
                self.assertFalse(is_prime(n))

    def test_two_and_ninety_seven_are_prime(self):
        self.assertTrue(is_prime(2))
        self.assertTrue(is_prime(97))


class TestShouldChangeColor(unittest.TestCase):
    def test_follows_is_prime(self):
        for count in range(-3, 50):
            with self.subTest(count=count):
                self.assertEqual(should_change_color(count), is_prime(count))


class TestWinner(unittest.TestCase):
    def test_highest_score_wins(self):
        self.assertEqual(winner([3, 7]), 1)
        self.assertEqual(winner([9, 2]), 0)

    def test_tie_has_no_winner(self):
        self.assertIsNone(winner([4, 4]))


if __name__ == "__main__":
    unittest.main()
