"""HabitTrack - a small command line habit tracking application.

Layers (see the conception document):

* ``models``      - Habit, Completion and the Period enumeration
* ``repository``  - SQLite persistence (the only module that touches SQL)
* ``analytics``   - pure functions that calculate streaks and reports
* ``service``     - validation and use cases, glue between CLI and storage
* ``cli``         - interactive menu
* ``fixtures``    - five demo habits with four weeks of example history
"""

__version__ = "1.0.0"
