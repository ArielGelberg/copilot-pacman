import argparse


def main():
    parser = argparse.ArgumentParser(description="Pacman for two players.")
    parser.add_argument("--console", action="store_true", help="run in the terminal (curses)")
    args = parser.parse_args()

    # Import lazily so each front end only needs its own library.
    if args.console:
        import curses

        from console_ui import run

        curses.wrapper(run)
    else:
        from gui import run

        run()


if __name__ == "__main__":
    main()
