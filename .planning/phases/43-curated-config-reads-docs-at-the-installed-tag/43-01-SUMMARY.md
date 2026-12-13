---
phase: 43-curated-config-reads-docs-at-the-installed-tag
plan: 01
subsystem: curated-config v1 evidence (run record and entry-point guard)
tags: [v1-path, run-record, guard-test, owner-decision-input]
requires: []
provides:
  - "43-v1-run.py: one-shot run of the eleven v1 subcommands on a scratch fixture (scratch HOME and GSD_HOME, PATH of node and git only, own process group per command, /proc leftover reaper)"
  - "43-V1-RUN.md: dated record, eleven rows, leftover processes none, real home unchanged, checkout config unchanged"
  - "tests/test_curated_config_v1_records.py: a v1 entry point may leave cli.py only with a dated owner remove row in tests/fixtures/curated_config_v2/v1_decisions.json (absent file = no decision yet)"
affects: [43-10, 43-11]
key-files:
  created:
    - .planning/phases/43-curated-config-reads-docs-at-the-installed-tag/43-v1-run.py
    - .planning/phases/43-curated-config-reads-docs-at-the-installed-tag/43-V1-RUN.md
    - tests/test_curated_config_v1_records.py
  modified:
    - Makefile
    - .pre-commit-config.yaml
decisions:
  - "No v1_decisions.json is written: the owner's keep, merge or remove decisions are plan 43-10's checkpoint"
  - "Row 7 (apply-review, exit 1) is evidence of the v1 path, not a bug fixed here"
metrics:
  tasks: 2
  commits: 2
---

# Phase 43 Plan 01: v1 run record and entry-point guard Summary

The eleven v1 curated-config subcommands ran once each, in the v1 path's order, on an isolated scratch fixture; the
dated record holds keys and changed paths only. A guard test keeps every v1 entry point in `cli.py` until the owner
writes a dated `remove` row. No v1 code changed.

## Commits

- `30d2ae6` docs(43-01): record one run of each v1 subcommand on a scratch fixture
- `3c7812d` test(43-01): guard the v1 entry points by the owner's decision rows

## The eleven rows (input for the owner decisions in 43-10)

| # | command | exit | output keys | changed files |
|---|---|---|---|---|
| 1 | ensure-project | 0 | ensured | project/.planning/config.json |
| 2 | apply-profile (--profile adaptive) | 0 | applied, key, value | project/.planning/config.json |
| 3 | apply-critical-agents | 0 | unconditional_written, heavy_sweep_applied, heavy_agents_written, degraded_reason | project/.planning/config.json |
| 4 | detect-execution-candidate | 0 | cli, model, rule (all null) | none |
| 5 | apply-execution (no --cli/--model after the null result) | 0 | cross_ai_execution_written, cross_ai_command_written, degraded_reason, runner, notes | project/.planning/config.json |
| 6 | detect-review-candidate | 0 | cli, model, rule (a non-null candidate on the host-free PATH) | none |
| 7 | apply-review (--cli/--model from row 6) | 1 | empty | none |
| 8 | detect-claude-md-path | 0 | path | none |
| 9 | apply-claude-md-path (--path ./AGENTS.md) | 0 | applied, key, value | project/.planning/config.json |
| 10 | detect-frontend | 0 | frontend_present | none |
| 11 | apply-workflow-defaults (--ui-phase true --ui-review true) | 0 | bundle_written, ui_phase, ui_review | project/.planning/config.json |

Tail lines: `leftover processes: none`, `real home: unchanged`, `checkout config: unchanged`.

## Checks (run by the chunk agent)

- Own copy run of the script under `tmp/` with `env -u TMPDIR -u TEMP -u TMP`: exit 0, printed `v1-run: wrote 43-V1-RUN.md`
  and `v1-run: scratch removed`; the record it wrote is byte-identical to the committed one; no `aikit-43-v1-*` folder left
  in the system temp folder; `.claude/gsd-core/VERSION` intact.
- Task 1 acceptance: 11 dated rows; 10 named functions; rows 1, 4, 5, 11 and the tripwire, leftover, real-home and
  checkout-config lines once each; no machine path in the record; no `subprocess.run(` in the script.
- Task 2 acceptance: 4 named functions, `TestV1GuardNonVacuity` once, `v1_decisions.json` once, listed in Makefile (1) and
  `.pre-commit-config.yaml` (2); no `tests/fixtures/curated_config_v2/v1_decisions.json`.
- `python3 tools/run_unittest_parallel.py tests.test_curated_config_v1_records tests.test_gate_scope`: 2/2 modules passed
  (8 and 62 tests).
- unit + arch under orch-guard: 212/212 modules passed, peak 7 runner processes, nothing killed.
- `make ruff`, `make pyright`, `make vulture`, `make pylint`, `make check-dogfood`: exit 0 each.
- Scope: `git diff --name-only abdb888..HEAD` prints exactly the five `files_modified` paths.
- Covering e2e modules: of the modules the staged mapper selects for these files, only
  `tests.test_ai_kit_gsd_curated_config_matrix` (146 s recorded) is over the 60 s commit budget; it was run at a clean
  HEAD under orch-guard after plan 43-02 (e340ae9, a tree that holds this plan's files): ok, 35 tests.

## Deviations

- The lane ran the script directly with `TMPDIR`, `TEMP` and `TMP` unset (the lane's TMPDIR points inside the checkout, so
  the plan's guarded first run would only have stopped with the designed message).
- Two extra private helpers in the script (`_shown_argv`, `_home_line`) and three in the test (`_iso_date`, `_row_problems`,
  `_replaced`); behaviour and messages as the plan states.
- `v1_entry_point_problems` reads `row["command"]` of every row with decision `remove` without first checking that the row
  is a dict: a malformed decision file makes the guard error instead of reporting a problem line (the guard still fails
  closed). Open for code review.
