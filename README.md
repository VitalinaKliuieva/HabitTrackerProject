# HabitTrack

A small Python command line application for building habits. Create daily or
weekly habits, check them off, and see your streaks.

Coursework project for *Object Oriented and Functional Programming with Python*
(DLBDSOOFPP01), Task 1 - author: Vitalina Kliuieva.

## Features

- Create and delete habits (daily or weekly) with a name and description
- Check off a habit - the current timestamp is stored
- Streak analytics: all habits, filter by periodicity, longest streak per habit,
  longest streak overall, current streak, most missed habits last month
- Data is kept in a local SQLite file between runs
- Five demo habits with four weeks of example history
- Analytics module written in a functional style (pure functions, `filter`/`map`/`reduce`/`takewhile`)
- 48 unit tests, standard library only (pytest optional)

## Requirements

- Python **3.7 or newer** (check with `python --version`; on some systems the command is `python3`)
- No third-party packages needed to run the app. `pytest` is optional for the tests.

## Setup

```bash
git clone https://github.com/VitalinaKliuieva/HabitTrackerProject.git
cd habit-tracker
python -m venv .venv                 # optional
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt      # optional, only installs pytest
```

## Launch

```bash
python main.py                 
python main.py --demo          
python main.py --db my.db      
python -m habit_tracker        
```


## Using the menu

```
==== MAIN MENU ====
 1) Create a habit
 2) List habits
 3) Check off a habit
 4) Delete a habit
 5) Analytics
 0) Exit
```

| Task | How |
|------|-----|
| **Create a habit** | Choose `1`, enter a name, an optional description, then `1` (daily) or `2` (weekly). Names must not be empty. |
| **Check off a habit** | Choose `3`, then type the habit's ID. The current time is recorded and your current streak is shown. |
| **Delete a habit** | Choose `4`, pick the ID and confirm with `y`. The habit's history is deleted too. |
| **Analyse** | Choose `5` and pick a report (all habits, by periodicity, longest/current streak, best overall, most missed last month). |
| **Load data** | Start with `python main.py --demo`. |

## How periods and streaks work

- Time is the **device's local time**, stored as ISO 8601 text (`2026-12-07T07:30:00`).
- A **daily** period is a calendar day (midnight to midnight); a **weekly** period is Monday to Sunday.
- A period is **completed** with at least one check-off. More check-offs in the same period count once.
- A period is **missed** only after it has ended. The running period never breaks a streak.
- Periods before the habit was created are ignored.
- **Longest streak** = longest run of consecutive completed periods. **Current streak** = the run ending in the current period (if done) or the previous one.

## Project structure

```
habit-tracker/
├── main.py                    # launch script
├── habit_tracker/
│   ├── models.py              # Period enum, Habit, Completion
│   ├── repository.py          # HabitRepository - all SQLite code
│   ├── analytics.py           # pure functions: streaks, filters, reports
│   ├── service.py             # HabitService - validation and use cases
│   ├── cli.py                 # interactive menu (calls the service only)
│   └── fixtures.py            # demo habits + 4 weeks of history
└── tests/                     # unit tests with fixed dates (no live clock)
```

The analytics functions are **pure**: they never modify their input, never read
the clock or the database, and are built from comprehensions, `filter`, `map`,
`functools.reduce` and `itertools.takewhile` instead of mutable counters.

Dependencies point one way: `cli -> service -> repository / analytics -> models`.

## Where each acceptance criterion is met

| Criterion | Where |
|-----------|-------|
| Python 3.7+ | Standard library only; no newer syntax is used |
| README + docstrings | this file; every public class and function has a docstring |
| Habit as a class | `Habit` in `habit_tracker/models.py` (plus `Completion`, `Period`) |
| Daily and weekly habits | `Period.DAILY` / `Period.WEEKLY` |
| 5 predefined habits (daily and weekly) | `habit_tracker/fixtures.py`, loaded with `python main.py --demo` |
| Creation and completion timestamps | `Habit.created_at`, `Completion.completed_at` |
| 4 weeks of example data per habit (test fixture) | `load_demo_data()`, used by `tests/test_analytics.py` |
| Persistence between sessions | SQLite via `habit_tracker/repository.py` |
| Analytics in functional style | `habit_tracker/analytics.py`: `get_all_habits`, `filter_by_periodicity`, `longest_streak_overall`, `longest_streak_for_habit` and more |
| CLI to create, delete, analyse | `habit_tracker/cli.py` (menu) |
| Unit tests | `tests/`, run with `python -m unittest discover` or `pytest` |

## Run the tests

```bash
python -m unittest discover -v    
pytest                              
```

Tests use fixed dates and an in-memory database, so results never depend on the day you run them.
