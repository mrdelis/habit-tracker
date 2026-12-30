# Habit Tracker

A small command-line habit tracker that stores habits and daily completions in a JSON file.

## Setup

Requires Python 3.7 or later. No third-party packages are needed.

Run the script from the repository directory:

```sh
python habit_tracker.py --help
```

## Usage

Add a habit, mark it complete, and list your habits:

```sh
python habit_tracker.py add "Read"
python habit_tracker.py complete 1
python habit_tracker.py list
python habit_tracker.py history
```

The `history` command shows each habit's completion marks for today and the previous
six calendar days. `X` means completed and `-` means not completed.

By default, data is stored in `habits.json` in the current working directory. To use
another file, pass `--data` before the command:

```sh
python habit_tracker.py --data my-habits.json add "Walk"
```

Completion dates in the data file must be real calendar dates in `YYYY-MM-DD` format.
Repeatedly completing the same habit on the same date is safe and does not add a
duplicate completion.

## Invalid data

If the JSON file is malformed or contains invalid habit data, the tracker prints an
error and exits with a nonzero status instead of overwriting the file. Correct the
JSON or restore a valid copy before using the tracker again.
