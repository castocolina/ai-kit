# Report export: implementation plan

Implements `evals/files/xdoc-requirements.md`.

### Task 1: Exporter

- [ ] Create `src/export/exporter.py` with `export_report(report, path)`, which writes the
  report's rows to `path` as a JSON array with one object per row.
- [ ] Run `python3 -m unittest tests.test_exporter` and confirm it passes.

### Task 2: Empty reports

Depends on Task 1.

- [ ] In `export_report`, when the report has no rows, write an empty JSON array `[]` to `path`.
- [ ] Add a `tests/test_exporter.py` case that exports an empty report and checks the file
  holds `[]`.
