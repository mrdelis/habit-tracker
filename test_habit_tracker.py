import contextlib
import io
import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from habit_tracker import (
    add_habit,
    complete_habit,
    current_streak,
    format_weekly_history,
    load_habits,
    main,
)


class HabitDataTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.data_path = Path(self.directory.name) / "habits.json"

    def write_habits(self, habits):
        self.data_path.write_text(
            json.dumps({"habits": habits}),
            encoding="utf-8",
        )

    def test_add_habit_strips_name_and_assigns_next_id(self):
        first = add_habit(self.data_path, "  Read  ")
        second = add_habit(self.data_path, "Walk")

        self.assertEqual(first["name"], "Read")
        self.assertEqual(first["id"], 1)
        self.assertEqual(second["id"], 2)
        self.assertEqual(load_habits(self.data_path), [first, second])

    def test_add_habit_rejects_empty_name(self):
        with self.assertRaisesRegex(ValueError, "cannot be empty"):
            add_habit(self.data_path, "  ")

    def test_complete_habit_records_date_and_is_idempotent(self):
        habit = add_habit(self.data_path, "Read")

        completed_habit, newly_completed = complete_habit(
            self.data_path,
            habit["id"],
            "2026-12-28",
        )
        duplicate_habit, duplicate_was_new = complete_habit(
            self.data_path,
            habit["id"],
            "2026-12-28",
        )

        self.assertTrue(newly_completed)
        self.assertFalse(duplicate_was_new)
        self.assertEqual(completed_habit["completions"], ["2026-12-28"])
        self.assertEqual(duplicate_habit["completions"], ["2026-12-28"])

    def test_complete_habit_defaults_to_today(self):
        habit = add_habit(self.data_path, "Read")

        completed_habit, newly_completed = complete_habit(
            self.data_path,
            habit["id"],
        )

        self.assertTrue(newly_completed)
        self.assertEqual(completed_habit["completions"], [date.today().isoformat()])

    def test_complete_habit_rejects_unknown_id(self):
        with self.assertRaisesRegex(ValueError, "no habit found"):
            complete_habit(self.data_path, 1, "2026-12-28")

    def test_complete_habit_rejects_invalid_or_noncanonical_date(self):
        habit = add_habit(self.data_path, "Read")

        for invalid_date in ("", "2026-02-30", "20261228", "not-a-date"):
            with self.subTest(invalid_date=invalid_date):
                with self.assertRaisesRegex(ValueError, "YYYY-MM-DD"):
                    complete_habit(self.data_path, habit["id"], invalid_date)

    def test_load_habits_rejects_corrupt_json(self):
        self.data_path.write_text('{"habits": [', encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "not valid JSON"):
            load_habits(self.data_path)

    def test_load_habits_rejects_invalid_completion_dates(self):
        self.write_habits(
            [
                {
                    "id": 1,
                    "name": "Read",
                    "created_at": "2026-12-28",
                    "completions": ["2026-02-30"],
                }
            ]
        )

        with self.assertRaisesRegex(ValueError, "invalid completion date"):
            load_habits(self.data_path)

    def test_load_habits_rejects_duplicate_ids(self):
        habit = {
            "id": 1,
            "name": "Read",
            "created_at": "2026-12-28",
            "completions": [],
        }
        self.write_habits([habit, dict(habit, name="Walk")])

        with self.assertRaisesRegex(ValueError, "duplicate habit ID 1"):
            load_habits(self.data_path)

    def test_add_reports_corrupt_json_without_overwriting(self):
        corrupt_data = '{"habits": ['
        self.data_path.write_text(corrupt_data, encoding="utf-8")
        errors = io.StringIO()

        with contextlib.redirect_stderr(errors):
            result = main(["--data", str(self.data_path), "add", "Read"])

        self.assertEqual(result, 1)
        self.assertIn("not valid JSON", errors.getvalue())
        self.assertEqual(self.data_path.read_text(encoding="utf-8"), corrupt_data)

    def test_complete_command_accepts_date_and_reports_it(self):
        habit = add_habit(self.data_path, "Read")
        output = io.StringIO()

        with contextlib.redirect_stdout(output):
            result = main(
                [
                    "--data",
                    str(self.data_path),
                    "complete",
                    str(habit["id"]),
                    "--date",
                    "2026-12-28",
                ]
            )

        self.assertEqual(result, 0)
        self.assertEqual(output.getvalue(), "Completed on 2026-12-28: Read\n")
        self.assertEqual(load_habits(self.data_path)[0]["completions"], ["2026-12-28"])

    def test_complete_command_defaults_to_today(self):
        habit = add_habit(self.data_path, "Read")
        output = io.StringIO()

        with contextlib.redirect_stdout(output):
            result = main(["--data", str(self.data_path), "complete", str(habit["id"])])

        self.assertEqual(result, 0)
        self.assertEqual(output.getvalue(), "Completed today: Read\n")
        self.assertEqual(
            load_habits(self.data_path)[0]["completions"],
            [date.today().isoformat()],
        )

    def test_complete_command_reports_duplicate_backdated_completion(self):
        habit = add_habit(self.data_path, "Read")
        complete_habit(self.data_path, habit["id"], "2026-12-28")
        output = io.StringIO()

        with contextlib.redirect_stdout(output):
            result = main(
                [
                    "--data",
                    str(self.data_path),
                    "complete",
                    str(habit["id"]),
                    "--date",
                    "2026-12-28",
                ]
            )

        self.assertEqual(result, 0)
        self.assertEqual(output.getvalue(), "Already completed on 2026-12-28: Read\n")


class CurrentStreakTests(unittest.TestCase):
    def setUp(self):
        self.today = date(2026, 12, 28)

    def test_counts_consecutive_days_including_today(self):
        completions = ["2026-12-26", "2026-12-27", "2026-12-28"]

        self.assertEqual(current_streak(completions, today=self.today), 3)

    def test_keeps_streak_if_not_completed_yet_today(self):
        completions = ["2026-12-26", "2026-12-27"]

        self.assertEqual(current_streak(completions, today=self.today), 2)

    def test_resets_after_a_missed_day(self):
        completions = ["2026-12-25", "2026-12-27"]

        self.assertEqual(current_streak(completions, today=self.today), 1)

    def test_list_displays_streak(self):
        today = date.today()
        completions = [
            (today - timedelta(days=1)).isoformat(),
            today.isoformat(),
        ]
        habit = {
            "id": 1,
            "name": "Read",
            "created_at": today.isoformat(),
            "completions": completions,
        }

        with tempfile.TemporaryDirectory() as directory:
            data_path = Path(directory) / "habits.json"
            data_path.write_text(
                json.dumps({"habits": [habit]}),
                encoding="utf-8",
            )
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                result = main(["--data", str(data_path), "list"])

        self.assertEqual(result, 0)
        self.assertIn("1. Read - done today - 2-day streak", output.getvalue())


class WeeklyHistoryTests(unittest.TestCase):
    def test_weekly_history_shows_seven_days_and_completion_marks(self):
        habit = {
            "id": 1,
            "name": "Read",
            "completions": ["2026-12-21", "2026-12-22", "2026-12-25", "2026-12-28"],
        }

        output = format_weekly_history([habit], today=date(2026, 12, 28))

        lines = output.splitlines()
        self.assertEqual(
            lines[0],
            "Weekly history: 2026-12-22 through 2026-12-28",
        )
        self.assertIn("Tue 12-22", lines[1])
        self.assertIn("Mon 12-28", lines[1])
        self.assertEqual(
            lines[2].split()[2:],
            ["X", "-", "-", "X", "-", "-", "X"],
        )

    def test_history_command_displays_weekly_history(self):
        today = date.today()
        habit = {
            "id": 1,
            "name": "Read",
            "created_at": today.isoformat(),
            "completions": [today.isoformat()],
        }

        with tempfile.TemporaryDirectory() as directory:
            data_path = Path(directory) / "habits.json"
            data_path.write_text(
                json.dumps({"habits": [habit]}),
                encoding="utf-8",
            )
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                result = main(["--data", str(data_path), "history"])

        self.assertEqual(result, 0)
        self.assertIn(
            f"Weekly history: {(today - timedelta(days=6)).isoformat()} through {today.isoformat()}",
            output.getvalue(),
        )
        self.assertIn("1. Read", output.getvalue())
        self.assertIn("X", output.getvalue())


if __name__ == "__main__":
    unittest.main()
