# Quick plan: safe area asset refresh

1. Inspect manifest validation, apply/reapply behavior, and the proposal interface.
2. Add real apply/reapply regression tests for owned refresh, protected edits, starter ownership, and legacy migration; reproduce failures.
3. Fix refresh and migration in `areas.py` without changing other workers' files.
4. Run the requested focused tests and scoped Ruff check; record results and any dependency on the other worker.
