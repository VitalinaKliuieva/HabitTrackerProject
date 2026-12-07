"""Command line interface: an interactive text menu.

The CLI contains no habit rules. It collects input, calls
:class:`~habit_tracker.service.HabitService` and prints the result.
"""

from __future__ import annotations

import argparse
from typing import Callable, List, Optional

from habit_tracker import __version__
from habit_tracker.fixtures import load_demo_data
from habit_tracker.models import Habit, Period
from habit_tracker.repository import HabitRepository
from habit_tracker.service import HabitNotFoundError, HabitService, ValidationError

BANNER = f"HabitTrack {__version__} - build habits that stick"

MAIN_MENU = """
==== MAIN MENU ====
 1) Create a habit
 2) List habits
 3) Check off a habit
 4) Delete a habit
 5) Analytics
 0) Exit"""

ANALYTICS_MENU = """
---- ANALYTICS ----
 1) All active habits
 2) Habits by periodicity (daily / weekly)
 3) Longest streak of one habit
 4) Longest streak of all habits
 5) Current streak of one habit
 6) Most missed habits last month
 0) Back"""

PERIOD_SHORTCUTS = {"1": "daily", "d": "daily", "2": "weekly", "w": "weekly"}


class HabitCLI:
    """Interactive menu. Input and output functions are injectable for tests."""

    def __init__(
        self,
        service: HabitService,
        input_fn: Callable[[str], str] = input,
        output_fn: Callable[[str], None] = print,
    ) -> None:
        self._service = service
        self._input = input_fn
        self._say = output_fn

    # ------------------------------------------------------------ main loop
    def run(self) -> None:
        """Show the menu until the user chooses to exit."""
        self._say(BANNER)
        actions = {
            "1": self._create,
            "2": self._list,
            "3": self._check_off,
            "4": self._delete,
            "5": self._analytics,
        }
        try:
            while True:
                self._say(MAIN_MENU)
                choice = self._input("Choose an option: ").strip().lower()
                if choice in ("0", "q", "exit"):
                    break
                action = actions.get(choice)
                if action is None:
                    self._say("Please choose a number from the menu.")
                    continue
                try:
                    action()
                except (ValidationError, HabitNotFoundError) as exc:
                    self._say(f"Error: {exc}")
        except (EOFError, KeyboardInterrupt):
            self._say("")
        self._say("Goodbye - keep going!")

    # ------------------------------------------------------------- actions
    def _create(self) -> None:
        name = self._input("Name: ")
        description = self._input("Description (optional): ")
        raw = self._input("Periodicity - 1) daily  2) weekly: ").strip().lower()
        habit = self._service.create_habit(
            name, description, PERIOD_SHORTCUTS.get(raw, raw)
        )
        self._say(f"Created habit #{habit.id}: {habit.name} ({habit.periodicity.value}).")

    def _list(self) -> None:
        habits = self._service.list_habits()
        if not habits:
            self._say("No habits yet - create one first.")
            return
        self._print_table(habits)

    def _check_off(self) -> None:
        habit = self._pick_habit("Which habit did you complete?")
        if habit is None:
            return
        done = self._service.check_off(habit.id)
        streak = self._service.current_streak(habit.id)
        self._say(
            f"Checked off '{habit.name}' at {done.completed_at:%Y-%m-%d %H:%M}. "
            f"Current streak: {streak} {self._unit(habit, streak)}."
        )

    def _delete(self) -> None:
        habit = self._pick_habit("Which habit do you want to delete?")
        if habit is None:
            return
        answer = self._input(
            f"Delete '{habit.name}' and its whole history? (y/N): "
        ).strip().lower()
        if answer in ("y", "yes"):
            self._service.delete_habit(habit.id)
            self._say(f"Deleted '{habit.name}'.")
        else:
            self._say("Nothing was deleted.")

    # ----------------------------------------------------------- analytics
    def _analytics(self) -> None:
        reports = {
            "1": self._report_all,
            "2": self._report_by_period,
            "3": self._report_longest_one,
            "4": self._report_longest_overall,
            "5": self._report_current_one,
            "6": self._report_most_missed,
        }
        while True:
            self._say(ANALYTICS_MENU)
            choice = self._input("Select a report: ").strip().lower()
            if choice in ("0", "b", "back"):
                return
            report = reports.get(choice)
            if report is None:
                self._say("Please choose a number from the menu.")
                continue
            try:
                report()
            except (ValidationError, HabitNotFoundError) as exc:
                self._say(f"Error: {exc}")

    def _report_all(self) -> None:
        habits = self._service.list_habits()
        if habits:
            self._print_table(habits)
        else:
            self._say("No habits yet.")

    def _report_by_period(self) -> None:
        raw = self._input("Periodicity - 1) daily  2) weekly: ").strip().lower()
        habits = self._service.list_habits(PERIOD_SHORTCUTS.get(raw, raw))
        if habits:
            self._print_table(habits)
        else:
            self._say("No habits with this periodicity.")

    def _report_longest_one(self) -> None:
        habit = self._pick_habit("Longest streak of which habit?")
        if habit:
            n = self._service.longest_streak(habit.id)
            self._say(f"Longest streak of '{habit.name}': {n} {self._unit(habit, n)}.")

    def _report_longest_overall(self) -> None:
        best = self._service.longest_streak_overall()
        if best is None or best[1] == 0:
            self._say("No streaks yet - check off a habit first.")
            return
        habit, n = best
        self._say(f"Best streak overall: '{habit.name}' with {n} {self._unit(habit, n)}.")

    def _report_current_one(self) -> None:
        habit = self._pick_habit("Current streak of which habit?")
        if habit:
            n = self._service.current_streak(habit.id)
            self._say(f"Current streak of '{habit.name}': {n} {self._unit(habit, n)}.")

    def _report_most_missed(self) -> None:
        ranking = self._service.most_missed_last_month()
        if not ranking:
            self._say("No habits yet.")
            return
        self._say("Missed periods last month:")
        for habit, missed in ranking:
            self._say(f"  {habit.name:<28} {missed}")

    # ------------------------------------------------------------- helpers
    def _pick_habit(self, question: str) -> Optional[Habit]:
        habits = self._service.list_habits()
        if not habits:
            self._say("No habits yet - create one first.")
            return None
        self._say(question)
        self._print_table(habits)
        raw = self._input("Habit id: ").strip()
        if not raw.isdigit():
            self._say("Please enter the numeric id of a habit.")
            return None
        return self._service.get_habit(int(raw))

    def _print_table(self, habits: List[Habit]) -> None:
        self._say(f"{'ID':>3}  {'Habit':<28} {'Period':<7} {'Streak':>6}")
        self._say("-" * 48)
        for h in habits:
            streak = self._service.current_streak(h.id)
            self._say(f"{h.id:>3}  {h.name:<28} {h.periodicity.value:<7} {streak:>6}")

    @staticmethod
    def _unit(habit: Habit, n: int) -> str:
        word = "day" if habit.periodicity is Period.DAILY else "week"
        return word if n == 1 else word + "s"


def main(argv: Optional[List[str]] = None) -> int:
    """Entry point: parse arguments, wire the layers together, run the menu."""
    parser = argparse.ArgumentParser(prog="habit-tracker", description="Habit tracking CLI")
    parser.add_argument("--db", default="habits.db", help="database file (default: habits.db)")
    parser.add_argument(
        "--demo",
        action="store_true",
        help="load five demo habits with four weeks of history (resets the chosen database)",
    )
    args = parser.parse_args(argv)

    repository = HabitRepository("demo_habits.db" if args.demo and args.db == "habits.db" else args.db)
    try:
        if args.demo:
            load_demo_data(repository)
            print("Demo data loaded (five habits, four weeks of history).")
        HabitCLI(HabitService(repository)).run()
    finally:
        repository.close()  # Exit: close the database connection
    return 0
