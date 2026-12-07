"""Allow ``python -m habit_tracker``."""

from habit_tracker.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
