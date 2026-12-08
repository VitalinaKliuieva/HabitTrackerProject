import os
import tempfile
import unittest
from datetime import datetime

from habit_tracker.models import Completion, Habit, Period
from habit_tracker.repository import HabitRepository
from habit_tracker.service import HabitNotFoundError, HabitService
from tests.helpers import NOW, make_service


class PersistenceTests(unittest.TestCase):
    def test_create_retrieve_delete(self):
        service, repo = make_service()
        created = service.create_habit("Run", "5 km", "daily")
        loaded = repo.get_habit(created.id)
        self.assertEqual((loaded.name, loaded.description), ("Run", "5 km"))
        self.assertEqual(loaded.created_at, NOW)
        service.delete_habit(created.id)
        self.assertIsNone(repo.get_habit(created.id))

    def test_delete_cascades_to_completions(self):
        service, repo = make_service()
        h = service.create_habit("Run")
        service.check_off(h.id)
        service.delete_habit(h.id)
        self.assertEqual(repo.list_completions(), [])

    def test_unknown_habit_raises(self):
        service, _ = make_service()
        with self.assertRaises(HabitNotFoundError):
            service.check_off(999)
        with self.assertRaises(HabitNotFoundError):
            service.delete_habit(999)

    def test_data_survives_reopening_the_database(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "habits.db")
            repo = HabitRepository(path)
            service = HabitService(repo, clock=lambda: NOW)
            h = service.create_habit("Read", "", "weekly")
            service.check_off(h.id)
            repo.close()

            reopened = HabitRepository(path)
            habits = reopened.list_habits()
            self.assertEqual([x.name for x in habits], ["Read"])
            self.assertIs(habits[0].periodicity, Period.WEEKLY)
            self.assertEqual(len(reopened.list_completions(h.id)), 1)
            reopened.close()

    def test_archived_habits_are_hidden_from_active_list(self):
        service, _ = make_service()
        h = service.create_habit("Old")
        service.archive_habit(h.id)
        self.assertEqual(service.list_habits(), [])


if __name__ == "__main__":
    unittest.main()
