import unittest
from datetime import date, datetime

from habit_tracker import analytics
from habit_tracker.models import Period
from tests.helpers import done, habit

D = lambda day, hour=12: datetime(2026, 12, day, hour)  # noqa: E731


class StreakTests(unittest.TestCase):
    def setUp(self):
        self.h = habit(datetime(2026, 12, 1))

    def test_no_completions(self):
        self.assertEqual(analytics.longest_streak_for_habit(self.h, []), 0)
        self.assertEqual(analytics.current_streak_for_habit(self.h, [], date(2026, 12, 5)), 0)

    def test_one_completed_period(self):
        c = done(D(2))
        self.assertEqual(analytics.longest_streak_for_habit(self.h, c), 1)

    def test_consecutive_periods(self):
        c = done(D(1), D(2), D(3), D(4))
        self.assertEqual(analytics.longest_streak_for_habit(self.h, c), 4)
        self.assertEqual(analytics.current_streak_for_habit(self.h, c, date(2026, 12, 4)), 4)

    def test_gap_resets_the_run(self):
        c = done(D(1), D(2), D(4), D(5), D(6))
        self.assertEqual(analytics.longest_streak_for_habit(self.h, c), 3)
        self.assertEqual(analytics.current_streak_for_habit(self.h, c, date(2026, 12, 6)), 3)

    def test_multiple_checkoffs_in_one_period_count_once(self):
        c = done(D(1, 8), D(1, 12), D(1, 20), D(2))
        self.assertEqual(analytics.longest_streak_for_habit(self.h, c), 2)

    def test_old_streak_is_not_current_after_a_missed_period(self):
        c = done(D(1), D(2), D(3))
        # 4th and 5th were missed, today is the 6th
        self.assertEqual(analytics.current_streak_for_habit(self.h, c, date(2026, 12, 6)), 0)
        self.assertEqual(analytics.longest_streak_for_habit(self.h, c), 3)

    def test_weekly_streak(self):
        w = habit(datetime(2026, 11, 2), Period.WEEKLY)  # created on a Monday
        c = done(datetime(2026, 11, 4), datetime(2026, 11, 12), datetime(2026, 11, 22))
        self.assertEqual(analytics.longest_streak_for_habit(w, c), 3)

    def test_other_habits_completions_are_ignored(self):
        c = done(D(1), D(2), habit_id=2)
        self.assertEqual(analytics.longest_streak_for_habit(self.h, c), 0)


if __name__ == "__main__":
    unittest.main()
