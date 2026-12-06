import unittest

from rules import should_change_color


class TestShouldChangeColor(unittest.TestCase):
    def test_true_on_positive_multiples_of_five(self):
        for count in (5, 10, 15, 100):
            with self.subTest(count=count):
                self.assertTrue(should_change_color(count))

    def test_false_otherwise(self):
        for count in (0, 1, 4, 6, 11):
            with self.subTest(count=count):
                self.assertFalse(should_change_color(count))


if __name__ == "__main__":
    unittest.main()
