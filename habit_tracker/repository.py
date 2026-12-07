"""SQLite persistence layer.

This is the only module that contains SQL. Everything above it works with
:class:`~habit_tracker.models.Habit` and
:class:`~habit_tracker.models.Completion` objects.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import List, Optional

from habit_tracker.models import Completion, Habit, Period

SCHEMA = """
CREATE TABLE IF NOT EXISTS habit (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL,
    description TEXT    NOT NULL DEFAULT '',
    periodicity TEXT    NOT NULL CHECK (periodicity IN ('daily', 'weekly')),
    created_at  TEXT    NOT NULL,
    archived    INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS completion (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    habit_id     INTEGER NOT NULL REFERENCES habit(id) ON DELETE CASCADE,
    completed_at TEXT    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_completion_habit_time
    ON completion (habit_id, completed_at);
"""


class HabitRepository:
    """Reads and writes habits and completions in a SQLite database.

    Args:
        path: file path of the database, or ``":memory:"`` for a throw-away
            database (used by the tests).
    """

    def __init__(self, path: str = "habits.db") -> None:
        self._conn = sqlite3.connect(path)
        self._conn.row_factory = sqlite3.Row
        # SQLite does not enforce foreign keys unless asked to.
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.executescript(SCHEMA)
        self._conn.commit()

    # ------------------------------------------------------------- habits
    def add_habit(self, habit: Habit) -> Habit:
        """Insert ``habit`` and return it with its new ``id`` set."""
        cur = self._conn.execute(
            "INSERT INTO habit (name, description, periodicity, created_at, archived) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                habit.name,
                habit.description,
                habit.periodicity.value,
                habit.created_at.isoformat(timespec="seconds"),
                int(habit.archived),
            ),
        )
        self._conn.commit()
        habit.id = cur.lastrowid
        return habit

    def get_habit(self, habit_id: int) -> Optional[Habit]:
        """Return the habit with ``habit_id`` or ``None`` if it does not exist."""
        row = self._conn.execute(
            "SELECT * FROM habit WHERE id = ?", (habit_id,)
        ).fetchone()
        return self._row_to_habit(row) if row else None

    def list_habits(self, include_archived: bool = False) -> List[Habit]:
        """Return all habits ordered by id (archived ones only on request)."""
        sql = "SELECT * FROM habit"
        if not include_archived:
            sql += " WHERE archived = 0"
        rows = self._conn.execute(sql + " ORDER BY id").fetchall()
        return [self._row_to_habit(r) for r in rows]

    def set_archived(self, habit_id: int, archived: bool = True) -> bool:
        """Archive or restore a habit. Returns ``False`` if it does not exist."""
        cur = self._conn.execute(
            "UPDATE habit SET archived = ? WHERE id = ?", (int(archived), habit_id)
        )
        self._conn.commit()
        return cur.rowcount > 0

    def delete_habit(self, habit_id: int) -> bool:
        """Delete a habit; its completions follow via ``ON DELETE CASCADE``."""
        cur = self._conn.execute("DELETE FROM habit WHERE id = ?", (habit_id,))
        self._conn.commit()
        return cur.rowcount > 0

    # -------------------------------------------------------- completions
    def add_completion(self, completion: Completion) -> Completion:
        """Insert a check-off event and return it with its ``id`` set."""
        cur = self._conn.execute(
            "INSERT INTO completion (habit_id, completed_at) VALUES (?, ?)",
            (completion.habit_id, completion.completed_at.isoformat(timespec="seconds")),
        )
        self._conn.commit()
        completion.id = cur.lastrowid
        return completion

    def list_completions(self, habit_id: Optional[int] = None) -> List[Completion]:
        """Return completions of one habit, or of all habits, oldest first."""
        sql = "SELECT * FROM completion"
        params: tuple = ()
        if habit_id is not None:
            sql += " WHERE habit_id = ?"
            params = (habit_id,)
        rows = self._conn.execute(sql + " ORDER BY completed_at, id", params).fetchall()
        return [
            Completion(
                id=r["id"],
                habit_id=r["habit_id"],
                completed_at=datetime.fromisoformat(r["completed_at"]),
            )
            for r in rows
        ]

    # ------------------------------------------------------------ utility
    def clear_all(self) -> None:
        """Remove every habit and completion (used by the demo-data loader)."""
        self._conn.execute("DELETE FROM completion")
        self._conn.execute("DELETE FROM habit")
        self._conn.execute("DELETE FROM sqlite_sequence")  # restart ids at 1
        self._conn.commit()

    def close(self) -> None:
        """Close the database connection."""
        self._conn.close()

    @staticmethod
    def _row_to_habit(row: sqlite3.Row) -> Habit:
        return Habit(
            id=row["id"],
            name=row["name"],
            description=row["description"],
            periodicity=Period(row["periodicity"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            archived=bool(row["archived"]),
        )
