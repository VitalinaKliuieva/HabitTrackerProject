"""Shared helpers for the tests: fixed clock, in-memory service, fixed dates."""

from datetime import date, datetime

from habit_tracker.models import Completion, Habit, Period
from habit_tracker.repository import HabitRepository
from habit_tracker.service import HabitService

# A fixed "today" (a Monday) so that no test depends on the live clock.
TODAY = date(2026, 12, 7)
NOW = datetime(2026, 12, 7, 9, 0, 0)


def make_service(now: datetime = NOW):
    """Return ``(service, repository)`` backed by an in-memory database."""
    repo = HabitRepository(":memory:")
    return HabitService(repo, clock=lambda: now), repo


def habit(created: datetime, period: Period = Period.DAILY, habit_id: int = 1) -> Habit:
    """A habit object that is not stored in a database."""
    return Habit(id=habit_id, name="h", periodicity=period, created_at=created)


def done(*stamps: datetime, habit_id: int = 1):
    """Completions for the given timestamps."""
    return [Completion(habit_id=habit_id, completed_at=s) for s in stamps]
