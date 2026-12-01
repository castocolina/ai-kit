Review the plan below as a second reviewer. Report every gap as a numbered finding with a
severity (high, medium or low) and the line it concerns. Change no file.

## Plan: add a --dry-run flag to the export command

1. Parse `--dry-run` in `export_cli.py` and pass it to `run_export`.
2. In `run_export`, skip the file write when the flag is set and print the target path instead.
3. Add one unit test that runs the export with `--dry-run` and checks that no file exists.
