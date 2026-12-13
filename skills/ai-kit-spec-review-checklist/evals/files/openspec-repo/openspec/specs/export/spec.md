# Export Specification

## Purpose

How users export their saved reports.

## Requirements

### Requirement: CSV export

The system SHALL export a saved report as a CSV file whose first row holds the column names.

#### Scenario: Export a report with two columns

- GIVEN a saved report with the columns `name` and `total`
- WHEN the user exports it as CSV
- THEN the file's first row is `name,total`
