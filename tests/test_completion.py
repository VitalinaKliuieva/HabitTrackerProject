import unittest
from datetime import date, datetime

from habit_tracker.models import Period
from tests.helpers import NOW, habit, make_service


class CompletionTests(unittest.TestCase):
    def test_check_off_records_current_timestamp(self):
        service, _ = make_service()
        h = service.create_habit("Run")
        c = service.check_off(h.id)
        self.assertEqual(c.completed_at, NOW)
        self.assertEqual(service.completions_for(h.id)[0].completed_at, NOW)

    def test_daily_period_key_is_the_calendar_day(self):
        h = habit(datetime(2026, 1, 1), Period.DAILY)
        self.assertEqual(h.period_key(datetime(2026, 12, 9, 23, 59)), date(2026, 12, 9))

    def test_weekly_period_key_is_monday(self):
        h = habit(datetime(2026, 1, 1), Period.WEEKLY)
        # Monday 7 Dec ... Sunday 13 Dec 2026 share one key
        for day in range(7, 14):
            self.assertEqual(h.period_key(date(2026, 12, day)), date(2026, 12, 7))
        self.assertEqual(h.period_key(date(2026, 12, 14)), date(2026, 12, 14))

    def test_midnight_belongs_to_the_new_day(self):
        h = habit(datetime(2026, 1, 1), Period.DAILY)
        self.assertNotEqual(
            h.period_key(datetime(2026, 12, 6, 23, 59, 59)),
            h.period_key(datetime(2026, 12, 7, 0, 0, 0)),
        )


if __name__ == "__main__":
    unittest.main()
