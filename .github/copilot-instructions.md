# Habit Tracker Repository Instructions

## Stack and compatibility
- Use Python 3.7+ syntax and APIs only.
- Use the Python standard library only; do not add third-party dependencies.
- Keep the project small and CLI-focused.

## CLI behavior
- Preserve existing command names and output behavior unless a change explicitly updates the CLI contract.
- Keep `argparse` subcommands and options consistent with the existing conventions.
- Use `--data` as the optional path to the JSON data file and place it before the subcommand.
- Update `README.md` Usage whenever CLI commands, options, output, or default behavior change.

## Data safety
- Treat malformed or invalid user JSON as an error. Never overwrite it during an add or completion attempt.
- Validate the JSON structure, habit fields, IDs, and completion dates before use.
- Preserve atomic save behavior: write to a temporary file in the destination directory, then replace the original.
- Preserve UTF-8 JSON output and the existing human-readable formatting.

## Testing
- Add focused `unittest` coverage for behavior changes and regressions.
- Use `TemporaryDirectory` and `tempfile`-based temporary files so tests do not touch real user data.
- Cover CLI output and return codes with `contextlib.redirect_stdout` and `contextlib.redirect_stderr` when relevant.
- For code changes, run `python -m unittest -v`.
