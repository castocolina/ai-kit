---
phase: 43-curated-config-reads-docs-at-the-installed-tag
plan: 06
subsystem: curated-config cascade facts (cascade.py, cli.py)
tags: [cascade, mvp, runtime-question, base-branch, key-source, offline]
requires: [43-05]
provides:
  - "`cascade --inventory <path> --project-dir <dir> [--offline]`: one JSON object {runtime {ask, host, runtimes, not_selectable, recommended}, base_branch {branch, verified, reason}, mvp_rigor {yes: mvp, no: standard}, keys {mvp, ui, granularity (with values)} each row {key, source}}; exit 2 on an unreadable inventory or a missing project folder"
  - "`cascade.MVP_RIGOR`, `GRANULARITIES`, `CASCADE_KEYS`, `PREFERRED_RUNTIME`, `BASE_BRANCH_TIMEOUT`, `runtime_question`, `base_branch`, `cascade_report`"
  - "base branch read through `node <gsd-tools> git base-branch --cwd <project>` only for a project-local gsd-core that matches the inventory's `gsd_core.path` (realpath); `--offline` spawns nothing"
affects: [43-07]
key-files:
  created:
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/cascade.py
    - tests/test_curated_config_cascade.py
  modified:
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/cli.py
    - Makefile
    - .pre-commit-config.yaml
decisions:
  - "none beyond the plan; the seed comment spans three lines and docstrings were shortened to fit the line limit"
metrics:
  tasks: 2
  commits: 2
---

# Phase 43 Plan 06: cascade subcommand Summary

`cascade` prints the facts the Step 2 message needs. The runtime question is asked only when another curated-config host
is installed; `claude` is recommended when selectable, and other detected runtimes are listed as not selectable. The base
branch comes from gsd-core's own resolver, run only through a project-local gsd-tools that matches the inventory; it is
unverified on a non-zero exit or gsd-tools' "WITHOUT verifying" warning and is never written. The output also carries
the MVP-to-rigor seed table (`yes` maps to `mvp`, `no` to `standard`; `rigorous` stays a plan edit) and each cascade key
with its source label. `--offline` spawns nothing, because the resolver can ask the git remote.

## Commits

- `376857d` feat(43-06): cascade subcommand with the MVP mapping, runtime question and base branch
- `b09a21b` test(43-06): cascade runtime, base-branch and key-source cases

## Checks (run by the chunk agent)

- Every acceptance line of Tasks 1-2 (`MVP_RIGOR`, the three public defs, `WITHOUT verifying`, `"not_selectable"`,
  `env=deps.env_fn()`, the inventory-mismatch and not-project-local reasons, `core.scope != "local"`, two `"cascade"`
  in cli.py, `_cmd_cascade`, the `_register_cascade_parser(sub)` call inside `_register_read_parsers`, the five test
  classes, the named tests, `tmp/p43-06/plan-base.txt` = dd684d2). cascade.py imports only `os`, `re`, `subprocess` and
  `gsd_catalog, gsd_docs, host`; no local variable named `host`; `_build_parser` unchanged.
- `tests.test_curated_config_cascade` 23 tests, `tests.test_curated_config_docs` 56,
  `tests.test_curated_config_gsd_docs_cli` 20, `tests.test_curated_config_plan_edit` 107, `tests.test_gate_scope` 62,
  `tests.test_arch` 120, `tests.test_arch_hardcoded_models` 23, `tests.test_skill_text_history` 45: all ok.
- unit + arch under orch-guard: 216/216 modules passed, peak 7 runner processes, nothing killed.
- Deferred e2e (the Task 1 lane reported its commit hook deferring it to push; it is the only e2e module over the
  60 s commit budget in `E2E_RECORDED_SECS`), run at a clean HEAD under orch-guard:
  `tests.test_ai_kit_gsd_curated_config_matrix` ok, 35 tests, 1/1 modules passed (153.2 s). Also run under the guard:
  `tests.test_curated_config_e2e` 21 tests and `tests.test_curated_config_apply_e2e` 8 tests, ok.
- `make ruff`, `make pyright`, `make vulture`, `make pylint`, `make check-dogfood`: exit 0 each.
- Scope: `git diff --name-only dd684d2..HEAD` prints exactly the five `files_modified` paths; the generated listings
  only gain `tests.test_curated_config_cascade`.
- SKILL.md: none changed (ai-kit-gsd-curated-config SKILL.md 420 lines, 4665 words before and after).

## For plan 43-07 (Step 2 wording)

The `cascade` JSON shape is `{"runtime": {"ask", "host", "runtimes", "not_selectable", "recommended"}, "base_branch":
{"branch", "verified", "reason"}, "mvp_rigor": {"yes": "mvp", "no": "standard"}, "keys": {"mvp": [{"key", "source"}],
"ui": [...], "granularity": [{"key", "source", "values"}]}}`. The runtime question offers only `runtime.runtimes` (each a
valid `inventory --host` value) and shows `runtime.not_selectable` as detected but not offered. `base_branch.reason` is
one of null, `offline`, `gsd-tools unavailable`, `gsd-tools not project-local`, `timeout`, `unreadable output`,
`gsd-tools exited <code>`, `defaulted without verifying`, `gsd-core differs from the inventory; re-run inventory`.
`cascade` without `--offline` can ask the target repository's git remote, so Step 2 runs `cascade --offline` whenever
the network answer was no, absent, or an offline or no-write request, exactly like `gsd-docs`. After a runtime answer
other than the host, Step 2 re-runs `inventory --host <answer>` and then `cascade` on the new inventory (same
`--offline` choice), shows its key sources and base branch, and keeps the owner's MVP, UI and granularity answers.

## Deviations

- The Task 1 test module imports `host` only from Task 2 on (Task 1's tests did not use it); the Task 2 helpers carry
  `str | None` annotations for pyright. Each task ran as its own lane from the plan's task text (anchors checked
  first, `tmp/run-2026-11-23/anchors-43-06.md`).
