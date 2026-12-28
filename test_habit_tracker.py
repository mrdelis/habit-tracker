import contextlib
import io
import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from habit_tracker import current_streak, main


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


if __name__ == "__main__":
    unittest.main()
