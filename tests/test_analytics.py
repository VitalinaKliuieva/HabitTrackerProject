import unittest
from datetime import date

from habit_tracker import analytics
from habit_tracker.fixtures import load_demo_data
from habit_tracker.models import Period
from habit_tracker.repository import HabitRepository
from tests.helpers import TODAY

NAMES = [
    "Drink water", "Read for 20 minutes", "Exercise",
    "Clean the kitchen", "Plan the coming week",
]


class AnalyticsTests(unittest.TestCase):
    def setUp(self):
        self.repo = HabitRepository(":memory:")
        load_demo_data(self.repo, today=TODAY)
        self.habits = self.repo.list_habits()
        self.completions = self.repo.list_completions()
        self.by_name = {h.name: h for h in self.habits}

    def test_fixture_has_five_habits_with_four_weeks_of_history(self):
        self.assertEqual([h.name for h in self.habits], NAMES)
        self.assertGreater(len(self.completions), 50)

    def test_fixture_loader_is_repeatable(self):
        load_demo_data(self.repo, today=TODAY)
        self.assertEqual(len(self.repo.list_habits()), 5)
        self.assertEqual(len(self.repo.list_completions()), len(self.completions))

    def test_get_all_habits_skips_archived(self):
        self.habits[0].archived = True
        self.assertEqual(len(analytics.get_all_habits(self.habits)), 4)

    def test_filter_by_periodicity(self):
        daily = analytics.filter_by_periodicity(self.habits, Period.DAILY)
        weekly = analytics.filter_by_periodicity(self.habits, Period.WEEKLY)
        self.assertEqual(len(daily), 3)
        self.assertEqual([h.name for h in weekly], NAMES[3:])

    def test_longest_streak_per_habit(self):
        expected = {
            "Drink water": 13, "Read for 20 minutes": 18, "Exercise": 7,
            "Clean the kitchen": 2, "Plan the coming week": 3,
        }
        for name, value in expected.items():
            self.assertEqual(
                analytics.longest_streak_for_habit(self.by_name[name], self.completions),
                value, name,
            )

    def test_current_streak_per_habit(self):
        expected = {
            "Drink water": 13, "Read for 20 minutes": 2, "Exercise": 3,
            "Clean the kitchen": 2, "Plan the coming week": 3,
        }
        for name, value in expected.items():
            self.assertEqual(
                analytics.current_streak_for_habit(self.by_name[name], self.completions, TODAY),
                value, name,
            )

    def test_longest_streak_overall(self):
        habit, length = analytics.longest_streak_overall(self.habits, self.completions)
        self.assertEqual((habit.name, length), ("Read for 20 minutes", 18))

    def test_longest_streak_overall_without_habits(self):
        self.assertIsNone(analytics.longest_streak_overall([], []))

    def test_previous_month(self):
        self.assertEqual(analytics.previous_month(date(2026, 12, 7)), (2026, 11))
        self.assertEqual(analytics.previous_month(date(2027, 1, 3)), (2026, 12))

    def test_most_missed_last_month(self):
        ranking = analytics.most_missed_last_month(
            self.habits, self.completions, (2026, 11), TODAY
        )
        counts = {h.name: n for h, n in ranking}
        # Exercise: missed 26, 18, 17, 10, 4 days ago = 11, 19, 20, 27 Nov and 3 Dec -> 4 in Nov
        self.assertEqual(counts["Exercise"], 4)
        self.assertEqual(ranking[0][0].name, "Exercise")
        self.assertEqual(counts["Plan the coming week"], 0)

    def test_accepts_any_iterable(self):
        habit, length = analytics.longest_streak_overall(
            iter(self.habits), iter(self.completions)
        )
        self.assertEqual((habit.name, length), ("Read for 20 minutes", 18))

    def test_inputs_are_not_modified(self):
        before = (list(self.habits), list(self.completions))
        analytics.longest_streak_overall(self.habits, self.completions)
        self.assertEqual((self.habits, self.completions), before)


if __name__ == "__main__":
    unittest.main()
