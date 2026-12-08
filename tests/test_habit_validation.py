import unittest

from habit_tracker.models import Habit, Period
from habit_tracker.service import ValidationError
from tests.helpers import make_service


class HabitValidationTests(unittest.TestCase):
    def setUp(self):
        self.service, _ = make_service()

    def test_rejects_empty_name(self):
        for bad in ("", "   ", None):
            with self.assertRaises(ValidationError):
                self.service.create_habit(bad, "", "daily")

    def test_rejects_too_long_name(self):
        with self.assertRaises(ValidationError):
            self.service.create_habit("x" * 61, "", "daily")

    def test_rejects_unsupported_period(self):
        for bad in ("monthly", "", "hourly"):
            with self.assertRaises(ValidationError):
                self.service.create_habit("Run", "", bad)

    def test_accepts_daily_and_weekly(self):
        daily = self.service.create_habit("Run", "", "daily")
        weekly = self.service.create_habit("Clean", "", "Weekly")
        self.assertIs(daily.periodicity, Period.DAILY)
        self.assertIs(weekly.periodicity, Period.WEEKLY)

    def test_name_is_trimmed(self):
        self.assertEqual(self.service.create_habit("  Run  ").name, "Run")

    def test_is_valid_period(self):
        self.assertTrue(Habit(periodicity=Period.WEEKLY).is_valid_period())
        self.assertFalse(Habit(periodicity="monthly").is_valid_period())


if __name__ == "__main__":
    unittest.main()
