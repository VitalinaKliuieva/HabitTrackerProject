import unittest
from datetime import date, datetime

from habit_tracker import analytics
from habit_tracker.models import Period
from tests.helpers import done, habit


class BoundaryTests(unittest.TestCase):
    def test_current_period_is_not_marked_missed(self):
        h = habit(datetime(2026, 12, 4))
        missed = analytics.missed_periods(h, [], today=date(2026, 12, 7))
        self.assertEqual(missed, [date(2026, 12, 4), date(2026, 12, 5), date(2026, 12, 6)])

    def test_unfinished_current_day_does_not_break_streak(self):
        h = habit(datetime(2026, 12, 1))
        c = done(datetime(2026, 12, 5), datetime(2026, 12, 6))
        self.assertEqual(analytics.current_streak_for_habit(h, c, date(2026, 12, 7)), 2)

    def test_checked_off_current_day_extends_streak(self):
        h = habit(datetime(2026, 12, 1))
        c = done(datetime(2026, 12, 5), datetime(2026, 12, 6), datetime(2026, 12, 7))
        self.assertEqual(analytics.current_streak_for_habit(h, c, date(2026, 12, 7)), 3)

    def test_habit_created_mid_week_counts_that_week(self):
        w = habit(datetime(2026, 12, 9, 15), Period.WEEKLY)  # Wednesday
        self.assertEqual(analytics.missed_periods(w, [], date(2026, 12, 14)), [date(2026, 12, 7)])

    def test_periods_before_creation_are_ignored(self):
        h = habit(datetime(2026, 12, 5))
        c = done(datetime(2026, 12, 1), datetime(2026, 12, 2), datetime(2026, 12, 5))
        self.assertEqual(analytics.longest_streak_for_habit(h, c), 1)
        self.assertEqual(analytics.missed_periods(h, c, date(2026, 12, 7)), [date(2026, 12, 6)])

    def test_iso_week_across_year_change(self):
        # 2026-12-28 is Monday of ISO week 53, 2027-01-04 is Monday of week 1
        w = habit(datetime(2026, 12, 21), Period.WEEKLY)
        c = done(datetime(2026, 12, 23), datetime(2026, 12, 30), datetime(2027, 1, 5))
        self.assertEqual(analytics.longest_streak_for_habit(w, c), 3)
        self.assertEqual(analytics.current_streak_for_habit(w, c, date(2027, 1, 6)), 3)

    def test_daily_streak_across_new_year(self):
        h = habit(datetime(2026, 12, 29))
        c = done(datetime(2026, 12, 30), datetime(2026, 12, 31), datetime(2027, 1, 1))
        self.assertEqual(analytics.longest_streak_for_habit(h, c), 3)


if __name__ == "__main__":
    unittest.main()
