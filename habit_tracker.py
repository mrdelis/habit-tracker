#!/usr/bin/env python3
"""A small command-line habit tracker backed by a JSON file."""

import argparse
import json
import os
import sys
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path


def _is_valid_completion_date(day):
    if not isinstance(day, str):
        return False
    try:
        return date.fromisoformat(day).isoformat() == day
    except ValueError:
        return False


def load_habits(path):
    if not path.exists():
        return []

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path} is not valid JSON: {exc}") from exc

    if not isinstance(data, dict) or not isinstance(data.get("habits"), list):
        raise ValueError(f"{path} must contain a JSON object with a 'habits' list")

    habit_ids = set()
    for habit in data["habits"]:
        if (
            not isinstance(habit, dict)
            or not isinstance(habit.get("id"), int)
            or isinstance(habit.get("id"), bool)
            or not isinstance(habit.get("name"), str)
            or not isinstance(habit.get("created_at"), str)
            or not isinstance(habit.get("completions"), list)
            or not all(isinstance(day, str) for day in habit["completions"])
        ):
            raise ValueError(f"{path} contains a habit with an invalid format")

        if habit["id"] in habit_ids:
            raise ValueError(f"{path} contains duplicate habit ID {habit['id']}")
        habit_ids.add(habit["id"])

        if not all(_is_valid_completion_date(day) for day in habit["completions"]):
            raise ValueError(
                f"{path} contains a habit with an invalid completion date"
            )

    return data["habits"]


def save_habits(path, habits):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            "w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as file:
            temporary_path = Path(file.name)
            json.dump({"habits": habits}, file, indent=2, ensure_ascii=False)
            file.write("\n")
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def add_habit(path, name):
    name = name.strip()
    if not name:
        raise ValueError("habit name cannot be empty")

    habits = load_habits(path)
    next_id = max((habit["id"] for habit in habits), default=0) + 1
    habit = {
        "id": next_id,
        "name": name,
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "completions": [],
    }
    habits.append(habit)
    save_habits(path, habits)
    return habit


def complete_habit(path, habit_id, completed_on=None):
    habits = load_habits(path)
    habit = next((item for item in habits if item["id"] == habit_id), None)
    if habit is None:
        raise ValueError(f"no habit found with ID {habit_id}")

    if completed_on is None:
        completed_on = date.today().isoformat()
    if not _is_valid_completion_date(completed_on):
        raise ValueError("completion date must be a valid YYYY-MM-DD date")
    if completed_on in habit["completions"]:
        return habit, False

    habit["completions"].append(completed_on)
    save_habits(path, habits)
    return habit, True


def current_streak(completions, today=None):
    completion_dates = {date.fromisoformat(day) for day in completions}
    current_day = today or date.today()
    if current_day not in completion_dates:
        current_day -= timedelta(days=1)

    streak = 0
    while current_day in completion_dates:
        streak += 1
        current_day -= timedelta(days=1)
    return streak


def format_weekly_history(habits, today=None):
    today = today or date.today()
    days = [today - timedelta(days=offset) for offset in reversed(range(7))]
    labels = [f"{habit['id']}. {habit['name']}" for habit in habits]
    label_width = max([len("Habit"), *(len(label) for label in labels)])
    weekdays = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
    columns = [
        f"{weekdays[day.weekday()]} {day:%m-%d}"
        for day in days
    ]
    lines = [
        f"Weekly history: {days[0].isoformat()} through {days[-1].isoformat()}",
        "  ".join([f"{'Habit':<{label_width}}", *(f"{column:>9}" for column in columns)]),
    ]

    for habit, label in zip(habits, labels):
        completions = set(habit["completions"])
        marks = [
            "X" if day.isoformat() in completions else "-"
            for day in days
        ]
        lines.append(
            "  ".join([f"{label:<{label_width}}", *(f"{mark:>9}" for mark in marks)])
        )

    return "\n".join(lines)


def build_parser():
    parser = argparse.ArgumentParser(description="Track daily habits in a JSON file.")
    parser.add_argument(
        "--data",
        type=Path,
        default=Path("habits.json"),
        help="JSON data file (default: habits.json)",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    add_parser = commands.add_parser("add", help="add a habit")
    add_parser.add_argument("name", help="habit name")

    complete_parser = commands.add_parser("complete", help="mark a habit complete")
    complete_parser.add_argument("id", type=int, help="habit ID")
    complete_parser.add_argument(
        "--date",
        help="completion date in YYYY-MM-DD format (default: today)",
    )

    commands.add_parser("list", help="list habits and today's completion status")
    commands.add_parser("history", help="show completion history for the last seven days")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "add":
            habit = add_habit(args.data, args.name)
            print(f"Added habit {habit['id']}: {habit['name']}")
        elif args.command == "complete":
            today = date.today().isoformat()
            completed_on = args.date or today
            habit, newly_completed = complete_habit(
                args.data,
                args.id,
                completed_on,
            )
            date_label = (
                "today"
                if completed_on == today
                else f"on {completed_on}"
            )
            if newly_completed:
                print(f"Completed {date_label}: {habit['name']}")
            else:
                print(f"Already completed {date_label}: {habit['name']}")
        elif args.command == "history":
            habits = load_habits(args.data)
            if not habits:
                print("No habits yet. Add one with: habit_tracker.py add \"Habit name\"")
            else:
                print(format_weekly_history(habits))
        else:
            habits = load_habits(args.data)
            if not habits:
                print("No habits yet. Add one with: habit_tracker.py add \"Habit name\"")
            else:
                today = date.today().isoformat()
                for habit in habits:
                    status = "done today" if today in habit["completions"] else "not done today"
                    streak = current_streak(habit["completions"])
                    print(
                        f"{habit['id']}. {habit['name']} - {status} - "
                        f"{streak}-day streak"
                    )
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
