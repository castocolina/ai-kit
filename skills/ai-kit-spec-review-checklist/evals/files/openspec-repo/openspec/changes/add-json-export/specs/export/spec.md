# Delta for Export

## ADDED Requirements

### Requirement: JSON export

The system SHALL export a saved report as a JSON array with one object per row, keyed by column
name.

#### Scenario: Export a report with two columns

- GIVEN a saved report with the columns `name` and `total` and one row `("a", 3)`
- WHEN the user exports it as JSON
- THEN the file holds `[{"name": "a", "total": 3}]`

## MODIFIED Requirements

### Requirement: PDF export

The system SHALL export a saved report as a PDF file with one table per page.

#### Scenario: Export a long report

- GIVEN a saved report with 120 rows
- WHEN the user exports it as PDF
- THEN every page holds one table and no row is split across pages
