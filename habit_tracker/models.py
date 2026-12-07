"""Domain objects: :class:`Period`, :class:`Habit` and :class:`Completion`.

Time zone convention
--------------------
All timestamps are *naive local date-times of the device* (``datetime.now()``)
and are stored as ISO 8601 strings, e.g. ``2026-12-07T07:30:00``.
A day therefore runs from local midnight to the next local midnight and a
week runs from Monday to Sunday (ISO 8601 weeks).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from enum import Enum
from typing import Optional, Union

DateLike = Union[date, datetime]


def to_date(value: DateLike) -> date:
    """Return the calendar date of a ``date`` or ``datetime``."""
    return value.date() if isinstance(value, datetime) else value


class Period(str, Enum):
    """Supported periodicities of a habit."""

    DAILY = "daily"
    WEEKLY = "weekly"

    @classmethod
    def parse(cls, value: Union[str, "Period"]) -> "Period":
        """Convert text such as ``"Daily"`` into a :class:`Period`.

        Raises:
            ValueError: if the text is not a supported periodicity.
        """
        if isinstance(value, cls):
            return value
        try:
            return cls(str(value).strip().lower())
        except ValueError:
            allowed = ", ".join(p.value for p in cls)
            raise ValueError(
                f"Unsupported periodicity {value!r}. Choose one of: {allowed}."
            ) from None

    def start_of(self, day: DateLike) -> date:
        """First day of the period that contains ``day``.

        Daily periods start on the day itself, weekly periods on Monday.
        Using the start date as period key keeps ordering and "next period"
        arithmetic trivial, also across ISO year boundaries.
        """
        day = to_date(day)
        if self is Period.DAILY:
            return day
        return day - timedelta(days=day.weekday())

    @property
    def length(self) -> timedelta:
        """Length of one period."""
        return timedelta(days=1 if self is Period.DAILY else 7)

    def next_start(self, start: date) -> date:
        """Start date of the period following the one that starts at ``start``."""
        return start + self.length

    def previous_start(self, start: date) -> date:
        """Start date of the period preceding the one that starts at ``start``."""
        return start - self.length


@dataclass
class Habit:
    """A task the user wants to repeat every day or every week."""

    id: Optional[int] = None
    name: str = ""
    description: str = ""
    periodicity: Period = Period.DAILY
    created_at: datetime = field(default_factory=datetime.now)
    archived: bool = False

    def period_key(self, day: DateLike) -> date:
        """Key (start date) of the habit period containing ``day``."""
        return self.periodicity.start_of(day)

    def is_valid_period(self) -> bool:
        """``True`` if the periodicity is one of the supported values."""
        return isinstance(self.periodicity, Period)


@dataclass
class Completion:
    """One check-off event of a habit."""

    habit_id: int
    completed_at: datetime
    id: Optional[int] = None
