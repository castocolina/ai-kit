# Report archive: requirements and tasks

## Requirements

1. The system SHALL move a saved report older than 90 days to the archive table.
2. The system SHALL keep an archived report readable from the report list.
3. The archive job SHALL be fast.

## Tasks

- [ ] 1. Create `src/archive/job.py` with `archive_old_reports(now)`, which moves every saved
  report whose `saved_at` is more than 90 days before `now` into the `archived_reports` table.
- [ ] 2. Create `src/reports/all_reports.py` with `list_reports()`, which returns the rows of
  both `saved_reports` and `archived_reports`.
- [ ] 3. Handle errors appropriately.
- [ ] 4. Run `python3 -m unittest tests.test_archive` and confirm it passes.
