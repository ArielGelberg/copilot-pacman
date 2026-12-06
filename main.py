import curses

from console_ui import run


def main():
    curses.wrapper(run)


if __name__ == "__main__":
    main()
