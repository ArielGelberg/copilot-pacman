"""Pure scoring and color rules."""

# Pacman color cycle, by name; the UI maps names to real colors.
PACMAN_COLORS = ("yellow", "cyan", "magenta", "green")
PLAYER_START_COLORS = ("yellow", "green")  # P1, P2


def is_prime(n):
    """True if n is a prime number. Checks divisors up to and including sqrt(n)."""
    if n < 2:
        return False
    divisor = 2
    while divisor * divisor <= n:
        if n % divisor == 0:
            return False
        divisor += 1
    return True


def should_change_color(count):
    """True when the dots-eaten count has just reached a prime number."""
    return is_prime(count)


def winner(scores):
    """Index of the single highest score, or None if the top score is tied."""
    best = max(scores)
    leaders = [i for i, score in enumerate(scores) if score == best]
    return leaders[0] if len(leaders) == 1 else None
