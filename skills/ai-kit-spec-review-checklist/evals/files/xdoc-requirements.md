# Report export: requirements

1. The system SHALL export a saved report as a CSV file whose first row holds the column names.
2. The system SHALL refuse to export a report with no rows and show "nothing to export".
3. Acceptance: exporting a report with the columns `name` and `total` produces a file whose
   first row is `name,total`; exporting an empty report produces no file and shows
   "nothing to export".
