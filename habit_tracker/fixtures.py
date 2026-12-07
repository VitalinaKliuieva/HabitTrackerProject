"""Predefined demo data: five habits with four weeks of example history.

The data is generated relative to ``today`` so the demo always looks current,
but the *pattern* (which periods are missed) is fixed, so streak results are
predictable and testable by passing a fixed ``today``.

=====================  ======  =============  ===============  ==============
Habit                  Period  Missed         Longest streak   Current streak
=====================  ======  =============  ===============  ==============
Drink water            daily   20, 13 d ago   13               13
Read for 20 minutes    daily   9, 3, 2 d ago  18               2
Exercise               daily   26,18,17,10,   7                3 (today open)
                               4, 0 d ago
Clean the kitchen      weekly  2 weeks ago    2                2
Plan the coming week   weekly  this week      3                3 (week open)
=====================  ======  =============  ===============  ==============
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from typing import List, Optional

from habit_tracker.models import Completion, Habit, Period
from habit_tracker.repository import HabitRepository

# (name, description, days ago on which the habit was NOT done)
DAILY_DEMO = [
    ("Drink water", "Drink two litres of water", {20, 13}),
    ("Read for 20 minutes", "Read a book before bed", {9, 3, 2}),
    ("Exercise", "At least 30 minutes of movement", {26, 18, 17, 10, 4, 0}),
]
# (name, description, weeks ago (0 = this week) in which it was NOT done)
WEEKLY_DEMO = [
    ("Clean the kitchen", "Deep clean of the kitchen", {2}),
    ("Plan the coming week", "Plan tasks and appointments", {0}),
]


def load_demo_data(
    repository: HabitRepository, today: Optional[date] = None
) -> List[Habit]:
    """Replace the database content with the demo habits.

    Safe to run more than once: existing data is cleared first.
    """
    today = today or date.today()
    repository.clear_all()
    habits: List[Habit] = []

    for name, description, missed in DAILY_DEMO:
        habit = repository.add_habit(
            Habit(
                name=name,
                description=description,
                periodicity=Period.DAILY,
                created_at=datetime.combine(today - timedelta(days=27), time(0, 0)),
            )
        )
        for days_ago in range(27, -1, -1):
            if days_ago in missed:
                continue
            stamp = datetime.combine(today - timedelta(days=days_ago), time(7, 30))
            repository.add_completion(Completion(habit_id=habit.id, completed_at=stamp))
        habits.append(habit)

    monday = today - timedelta(days=today.weekday())
    for name, description, missed in WEEKLY_DEMO:
        habit = repository.add_habit(
            Habit(
                name=name,
                description=description,
                periodicity=Period.WEEKLY,
                created_at=datetime.combine(monday - timedelta(weeks=3), time(0, 0)),
            )
        )
        for weeks_ago in range(3, -1, -1):
            if weeks_ago in missed:
                continue
            stamp = datetime.combine(monday - timedelta(weeks=weeks_ago), time(18, 0))
            repository.add_completion(Completion(habit_id=habit.id, completed_at=stamp))
        habits.append(habit)

    return habits
