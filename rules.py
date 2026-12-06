"""Pure scoring and color rules."""

# Pacman color cycle, by name; the UI maps names to real colors.
PACMAN_COLORS = ("yellow", "cyan", "magenta", "green")


def should_change_color(count):
    """True when the dots-eaten count has just reached a positive multiple of 5."""
    return count > 0 and count % 5 == 0
