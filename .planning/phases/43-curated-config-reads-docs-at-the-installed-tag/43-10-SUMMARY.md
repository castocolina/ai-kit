---
phase: 43-curated-config-reads-docs-at-the-installed-tag
plan: 10
subsystem: curated-config
tags: [v1-path, owner-decision, backlog]
requires: [43-01, 43-09]
provides:
  - "The owner's dated decision for each of the eleven v1 subcommands (all merge) in tests/fixtures/curated_config_v2/v1_decisions.json"
  - "Backlog entries 999.37 to 999.47, one per merge row"
affects: [43-11]
key-files:
  created:
    - tests/fixtures/curated_config_v2/v1_decisions.json
  modified:
    - .planning/ROADMAP.md
requirements-completed: [CUR-10]
duration: 15min
completed: 2026-11-28
executor: "orchestrator, main checkout, native (cross_ai false)"
---

# Phase 43 Plan 10: owner decisions on the v1 subcommands

Commit: `a1b4774` (`docs(43-10): owner decisions on the v1 subcommands`).

## Decisions

The owner was shown the eleven commands, what each does and its row in `43-V1-RUN.md`, with no recommendation. The reply
was the single word "Merge" on 2026-11-28, read as merge for all eleven (the reading is recorded in the run ledger).

| Command | Decision |
|---|---|
| ensure-project | merge |
| apply-profile | merge |
| apply-critical-agents | merge |
| detect-execution-candidate | merge |
| apply-execution | merge |
| detect-review-candidate | merge |
| apply-review | merge |
| detect-claude-md-path | merge |
| apply-claude-md-path | merge |
| detect-frontend | merge |
| apply-workflow-defaults | merge |

No notes were given. Each merge row became one backlog entry (999.37 to 999.47) with the plan's goal statement; no v1
code, parser, reference or test changed (`git diff --name-only HEAD^ HEAD -- skills/` is empty).

## Verification

- `python3 tmp/p43-10/check_answers.py`: `answers: ok 11`.
- `python3 tools/run_unittest_parallel.py tests.test_curated_config_v1_records`: 9 tests, ok.
- Commit hook: full unit+arch run (shared fixture), 217/217 modules passed; the matrix e2e module is deferred to push.
- `make check-dogfood`: `check-dogfood: ok`.

## Deviations

- The `gsd-tools query commit` helper timed out after 30 s mid-hook; the orphaned hook was waited out (no index lock was
  left) and the staged files were committed with `git commit`, hooks running.
