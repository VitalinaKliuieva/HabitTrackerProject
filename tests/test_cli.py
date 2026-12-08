import unittest

from habit_tracker.cli import HabitCLI
from tests.helpers import make_service


def run_cli(service, *answers):
    """Run the CLI with scripted answers; return everything it printed."""
    feed = iter(answers)
    out = []

    def fake_input(prompt):
        try:
            return next(feed)
        except StopIteration:
            raise EOFError from None  # like Ctrl-D at a real prompt

    HabitCLI(service, input_fn=fake_input, output_fn=out.append).run()
    return "\n".join(out)


class CliTests(unittest.TestCase):
    def test_create_list_check_off_and_exit(self):
        service, _ = make_service()
        text = run_cli(
            service,
            "1", "Walk the dog", "30 minutes", "1",   # create (daily)
            "2",                                      # list
            "3", "1",                                 # check off #1
            "0",
        )
        self.assertIn("Created habit #1: Walk the dog (daily)", text)
        self.assertIn("Checked off 'Walk the dog'", text)
        self.assertIn("Current streak: 1 day.", text)
        self.assertIn("Goodbye", text)

    def test_validation_error_is_shown_not_raised(self):
        service, _ = make_service()
        text = run_cli(service, "1", "", "", "daily", "0")
        self.assertIn("Error: The habit name must not be empty.", text)

    def test_delete_requires_confirmation(self):
        service, _ = make_service()
        service.create_habit("Run")
        run_cli(service, "4", "1", "n", "0")
        self.assertEqual(len(service.list_habits()), 1)
        run_cli(service, "4", "1", "y", "0")
        self.assertEqual(service.list_habits(), [])

    def test_analytics_menu(self):
        service, _ = make_service()
        service.create_habit("Run")
        text = run_cli(service, "5", "4", "6", "0", "0")
        self.assertIn("No streaks yet", text)
        self.assertIn("Missed periods last month", text)

    def test_unknown_menu_choice(self):
        service, _ = make_service()
        self.assertIn("Please choose", run_cli(service, "x", "0"))

    def test_end_of_input_exits_cleanly(self):
        service, _ = make_service()
        self.assertIn("Goodbye", run_cli(service))  # no answers -> EOFError


if __name__ == "__main__":
    unittest.main()
