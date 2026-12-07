"""Analytics module, written in the functional programming paradigm.

Every function here is *pure*: it receives ordinary data (habits,
completions and, where it matters, an explicit ``today``), returns a new
value and never changes its inputs, touches the database or reads the clock.
Loops with mutable counters are avoided; the code is built from
comprehensions, ``filter``, ``map``, ``max``, ``functools.reduce`` and
``itertools.takewhile`` instead. Results therefore depend on the arguments
only, which makes them easy to test with fixed dates.

Streak rules
------------
* A period is *completed* if it contains at least one check-off. Several
  check-offs in the same period count once.
* A period is *missed* only after it has ended without a check-off. The
  current, still running period can never break a streak.
* Periods before the habit was created are ignored.
* The *longest streak* is the longest run of consecutive completed periods.
* The *current streak* is the run of consecutive completed periods that ends
  in the current period (if it is already done) or in the previous one.
"""

from __future__ import annotations

from datetime import date
from functools import reduce
from itertools import count, takewhile
from typing import FrozenSet, Iterable, List, Optional, Tuple

from habit_tracker.models import Completion, Habit, Period


# ------------------------------------------------------------------ listing
def get_all_habits(habits: Iterable[Habit]) -> List[Habit]:
    """Return all currently tracked (non-archived) habits."""
    return list(filter(lambda h: not h.archived, habits))


def filter_by_periodicity(habits: Iterable[Habit], period: Period) -> List[Habit]:
    """Return the habits whose periodicity equals ``period`` (daily or weekly)."""
    wanted = Period.parse(period)
    return list(filter(lambda h: h.periodicity is wanted, habits))


# ----------------------------------------------------------------- helpers
def completed_periods(
    habit: Habit, completions: Iterable[Completion]
) -> FrozenSet[date]:
    """Start dates of all periods in which ``habit`` was checked off.

    Completions of other habits, and completions that fall before the period
    in which the habit was created, are ignored.
    """
    first = habit.period_key(habit.created_at)
    own = filter(lambda c: c.habit_id == habit.id, completions)
    keys = map(lambda c: habit.period_key(c.completed_at), own)
    return frozenset(filter(lambda key: key >= first, keys))


def missed_periods(
    habit: Habit, completions: Iterable[Completion], today: date
) -> List[date]:
    """Start dates of finished periods without any check-off.

    The period containing ``today`` is still running and is never reported.
    """
    done = completed_periods(habit, completions)
    length = habit.periodicity.length
    first = habit.period_key(habit.created_at)
    finished = (habit.period_key(today) - first) // length  # periods already over
    starts = (first + i * length for i in range(max(finished, 0)))
    return [start for start in starts if start not in done]


def _longest_run(starts: Iterable[date], period: Period) -> int:
    """Length of the longest run of consecutive period start dates."""

    def step(state: Tuple[int, int, Optional[date]], start: date):
        best, run, previous = state
        run = run + 1 if previous is not None and start == period.next_start(previous) else 1
        return max(best, run), run, start

    best, _, _ = reduce(step, sorted(starts), (0, 0, None))
    return best


# ----------------------------------------------------------------- streaks
def longest_streak_for_habit(habit: Habit, completions: Iterable[Completion]) -> int:
    """Return the longest run of consecutive completed periods of one habit."""
    return _longest_run(completed_periods(habit, completions), habit.periodicity)


def current_streak_for_habit(
    habit: Habit, completions: Iterable[Completion], today: date
) -> int:
    """Return the consecutive completed periods up to the latest eligible one.

    If the current period is already completed it is part of the streak;
    otherwise counting starts at the previous period, so that a day or week
    that is not over yet does not reset the streak.
    """
    done = completed_periods(habit, completions)
    length = habit.periodicity.length
    current = habit.period_key(today)
    start = current if current in done else current - length
    walking_back = (start - i * length for i in count())
    return sum(1 for _ in takewhile(lambda s: s in done, walking_back))


def longest_streak_overall(
    habits: Iterable[Habit], completions: Iterable[Completion]
) -> Optional[Tuple[Habit, int]]:
    """Return ``(habit, length)`` for the longest streak of all defined habits.

    Returns ``None`` if there are no habits. On a tie the habit that comes
    first in ``habits`` wins.
    """
    completions = tuple(completions)
    scored = ((h, longest_streak_for_habit(h, completions)) for h in habits)
    return max(scored, key=lambda pair: pair[1], default=None)


# ----------------------------------------------------------------- reports
def previous_month(today: date) -> Tuple[int, int]:
    """Return ``(year, month)`` of the calendar month before ``today``."""
    return (today.year - 1, 12) if today.month == 1 else (today.year, today.month - 1)


def most_missed_last_month(
    habits: Iterable[Habit],
    completions: Iterable[Completion],
    month: Tuple[int, int],
    today: date,
) -> List[Tuple[Habit, int]]:
    """Rank habits by the number of periods missed in ``month``.

    Args:
        month: ``(year, month)`` to report on, e.g. ``previous_month(today)``.
        today: the current date; unfinished periods are not counted.

    A period belongs to the month in which it *starts*. The result is sorted
    by missed periods (highest first) and then by habit name.
    """
    completions = tuple(completions)
    wanted = tuple(month)

    def missed_in_month(habit: Habit) -> int:
        in_month = filter(
            lambda s: (s.year, s.month) == wanted,
            missed_periods(habit, completions, today),
        )
        return sum(1 for _ in in_month)

    ranked = [(h, missed_in_month(h)) for h in habits]
    return sorted(ranked, key=lambda pair: (-pair[1], pair[0].name.lower()))
