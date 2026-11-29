---
phase: 44-curated-config-writes-the-agreed-settings
plan: 01
subsystem: curated-config write path (value checks, write order, write-verb spy)
tags: [write-path, validation, effort, model-ids, gsd-tools-only]
requires: []
provides:
  - "roles.GSD_EFFORTS, roles.HOST_EFFORT_CLAMP, roles.effort_problem, roles.effort_clamp_note"
  - "cross_ai.ID_CHECKED_KEY_PREFIXES, cross_ai.CODEX_SLOT_PREFIX, cross_ai.model_value_problem"
  - "apply._entry_value_problem (first check in preflight, before the strict encoder; 44-03 extends it)"
  - "apply._user_defaults_problem, apply.USER_CONFIG_DIRS, apply._user_root_problem (preflight refusals before the marker)"
  - "apply.inputs_has_work (empty plan on an existing config returns before the marker), apply.effort_notes (dry-run key effort_notes)"
  - "apply.WRITE_FIRST and the four-part apply.write_order"
  - "plan_edit._value_refusal (first statement of _special_keys, force-immune)"
  - "tests: WRITE_VERBS, READ_VERBS, _gsd_verbs, TestEffortValidation, TestWriteOrderAndSpy, TestWritePathDiscipline._NO_WRITE_MODULES (44-02 adds effort_jev.py, 44-05 skill_wiring.py), TestEffortTablesDrift (e2e tier)"
affects: [44-02, 44-03, 44-05]
key-files:
  created: []
  modified:
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/roles.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/cross_ai.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/apply.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/plan_edit.py
    - tests/test_curated_config_apply.py
    - tests/test_curated_config_plan_edit.py
    - tests/test_curated_config_apply_e2e.py
decisions:
  - "No direct config write existed to convert: the v1 commands are unchanged; every apply write stays a gsd-tools config-set (plus config-new-project on a created config), now pinned by a seam spy"
metrics:
  tasks: 3
  commits: 3
---

# Phase 44 Plan 01: write path, effort and model checks Summary

An `effort.*` value outside the installed gsd-core's set, or a model key value of the wrong type or shape, now refuses
dry run, apply and `plan-set` (force included) with exit 2, the key named and the value never echoed, before any marker
or write. `minimal` on claude and codex is accepted and listed in the dry run's `effort_notes`. `graphify.enabled` is
written before `graphify.auto_update`. A seam spy proves an apply sends no gsd-tools write verb but `config-set` (and
`config-new-project` on a created config); an unplanned key survives; an empty plan on an existing config opens no
marker and takes no backup; a second apply writes nothing. A config path resolving into a user-level folder, and a
config creation that would make gsd-core rewrite a legacy user-level `defaults.json`, are refused before the marker.

## Commits

- `33868cc` feat(44-01): validate effort and model values before any write and note host clamps
- `6b44291` feat(44-01): rank graphify.enabled first and pin config-set as the only write verb
- `5f0e6b1` feat(44-01): refuse an invalid effort in plan-set and check the effort tables for drift

## Lane history

pi `router-env/my-coding` through the project runner, one fix-up lane per task from the start (anchors checked first,
`tmp/run-2026-11-23/anchors-44-01.md`): lane a (Task 1) ok in 260 s, lane b (Task 2) ok in 300 s, lane c (Task 3) ok
in 209 s; each `status=ok attempts=1`, each committed once; no further fix-up.

## Checks (run by the chunk agent)

- `tests.test_curated_config_apply` 124 tests (after Task 1) and 134 tests (after Task 2), `tests.test_arch_hardcoded_models`
  23, `tests.test_curated_config_followups` 32, `tests.test_curated_config_plan_edit` 115, `tests.test_curated_config_apply_e2e`
  10: all ok.
- Every acceptance grep of the three tasks printed its expected count (Task 1: 1,1,2,1,1,1,1,1,5; Task 2: 1,1, old
  `write_order` body 0, 1,10,3,1; Task 3: 1,1,3,2); each commit subject matches.
- Scope: the three commits touch exactly the seven `files_modified` paths.
- Gates at 5f0e6b1: unit+arch under orch-guard `217/217 modules passed` (peak 7 runner processes, nothing killed);
  `make ruff`, `make pyright`, `make vulture`, `make pylint` Passed; `make check-dogfood` ok (stale-digest lines are
  informational); the commit hook deferred `tests.test_ai_kit_gsd_curated_config_matrix` to push and the chunk agent ran
  it under the guard at the clean HEAD: 35 tests ok in 149.9 s, `1/1 modules passed`.
- Real-config audit after each lane: only host-session paths (`~/.codex` daemon logs and models cache,
  `~/.claude/skills/synced`); nothing under `~/.config/opencode`, `~/.pi` config or `~/.gsd`.

## Deviations

None. Every plan anchor matched HEAD (`_tree_snapshot` is imported by the test module, not defined there; noted in the
anchors file). No existing test changed outcome: the only apply test setting a model key uses a valid id.
