"""Service layer: validation and use cases.

The CLI talks only to :class:`HabitService`. The service validates input,
asks the repository to store or load data, and calls the pure analytics
functions. The clock is injected so tests can use fixed dates.
"""

from __future__ import annotations

from datetime import datetime
from typing import Callable, List, Optional, Tuple, Union

from habit_tracker import analytics
from habit_tracker.models import Completion, Habit, Period
from habit_tracker.repository import HabitRepository


class ValidationError(ValueError):
    """Raised when user input is not acceptable."""


class HabitNotFoundError(LookupError):
    """Raised when a habit id does not exist."""


class HabitService:
    """Coordinates creating, checking off, deleting and analysing habits."""

    MAX_NAME_LENGTH = 60

    def __init__(
        self,
        repository: HabitRepository,
        clock: Callable[[], datetime] = datetime.now,
    ) -> None:
        self._repo = repository
        self._clock = clock

    # ------------------------------------------------------------ commands
    def create_habit(
        self,
        name: str,
        description: str = "",
        periodicity: Union[str, Period] = Period.DAILY,
    ) -> Habit:
        """Validate the input and store a new habit."""
        name = (name or "").strip()
        if not name:
            raise ValidationError("The habit name must not be empty.")
        if len(name) > self.MAX_NAME_LENGTH:
            raise ValidationError(
                f"The habit name must have at most {self.MAX_NAME_LENGTH} characters."
            )
        try:
            period = Period.parse(periodicity)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc
        habit = Habit(
            name=name,
            description=(description or "").strip(),
            periodicity=period,
            created_at=self._clock().replace(microsecond=0),
        )
        return self._repo.add_habit(habit)

    def check_off(self, habit_id: int, when: Optional[datetime] = None) -> Completion:
        """Record a completion for ``habit_id`` (now, unless ``when`` is given)."""
        habit = self.get_habit(habit_id)
        stamp = (when or self._clock()).replace(microsecond=0)
        return self._repo.add_completion(Completion(habit_id=habit.id, completed_at=stamp))

    def delete_habit(self, habit_id: int) -> Habit:
        """Delete a habit and its history; returns the deleted habit."""
        habit = self.get_habit(habit_id)
        self._repo.delete_habit(habit_id)
        return habit

    def archive_habit(self, habit_id: int) -> Habit:
        """Hide a habit from the active list but keep its history."""
        habit = self.get_habit(habit_id)
        self._repo.set_archived(habit_id, True)
        habit.archived = True
        return habit

    # ------------------------------------------------------------- queries
    def get_habit(self, habit_id: int) -> Habit:
        """Return a habit or raise :class:`HabitNotFoundError`."""
        habit = self._repo.get_habit(habit_id)
        if habit is None:
            raise HabitNotFoundError(f"There is no habit with id {habit_id}.")
        return habit

    def list_habits(self, periodicity: Union[None, str, Period] = None) -> List[Habit]:
        """Active habits, optionally only the daily or only the weekly ones."""
        habits = analytics.get_all_habits(self._repo.list_habits(include_archived=True))
        if periodicity is not None:
            try:
                habits = analytics.filter_by_periodicity(habits, Period.parse(periodicity))
            except ValueError as exc:
                raise ValidationError(str(exc)) from exc
        return habits

    def completions_for(self, habit_id: int) -> List[Completion]:
        """Check-off history of one habit, oldest first."""
        self.get_habit(habit_id)
        return self._repo.list_completions(habit_id)

    # ----------------------------------------------------------- analytics
    def today(self):
        """Current local date according to the injected clock."""
        return self._clock().date()

    def longest_streak(self, habit_id: int) -> int:
        habit = self.get_habit(habit_id)
        return analytics.longest_streak_for_habit(habit, self._repo.list_completions(habit_id))

    def current_streak(self, habit_id: int) -> int:
        habit = self.get_habit(habit_id)
        return analytics.current_streak_for_habit(
            habit, self._repo.list_completions(habit_id), self.today()
        )

    def longest_streak_overall(self) -> Optional[Tuple[Habit, int]]:
        return analytics.longest_streak_overall(
            self.list_habits(), self._repo.list_completions()
        )

    def most_missed_last_month(self) -> List[Tuple[Habit, int]]:
        today = self.today()
        return analytics.most_missed_last_month(
            self.list_habits(),
            self._repo.list_completions(),
            analytics.previous_month(today),
            today,
        )
