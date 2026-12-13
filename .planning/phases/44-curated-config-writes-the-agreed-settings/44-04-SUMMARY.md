---
phase: 44-curated-config-writes-the-agreed-settings
plan: 04
subsystem: curated-config graphify flags
tags: [graphify, owner-false, inventory-fact, write-order]
requires: [44-03]
provides:
  - "inventory project fact project.graphify_installed (bool, deps.which_fn('graphify') is not None, fixed at inventory time); plan_io._validate_project refuses a non-bool value"
  - "workflow_defaults: GRAPHIFY_ENABLED_EFFECT, GRAPHIFY_AUTO_UPDATE_EFFECT, GRAPHIFY_NOTE, GRAPHIFY_UNCHECKED_NOTE, GRAPHIFY_AUTO_KEPT_NOTE, GRAPHIFY_WHY; graphify_specs(project, existing, root_values) called at the end of defaults_layer; note kind graphify_note"
  - "presets.PROBED_EXTRA_KEYS + graphify.enabled, graphify.auto_update (never managed)"
  - "recommend.OWNER_FALSE_KEPT = (workflow.plan_check, graphify.enabled, graphify.auto_update)"
  - "apply: AUTO_UPDATE_HELD_WHY and _hold_auto_update(rows, live, live_root) in diff_entries (auto_update true only when graphify.enabled is true after the apply)"
  - "tests: _inventory and _graphify_plan helpers, TestGraphifyTracer, TestGraphifyFlags in tests/test_curated_config_defaults.py; test_installed_gsd_accepts_the_graphify_keys in tests/test_curated_config_apply_e2e.py"
affects: [44-08, 44-10, 44-11]
key-files:
  modified:
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/inventory.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/plan_io.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/presets.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/workflow_defaults.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/recommend.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/apply.py
    - tests/test_curated_config_defaults.py
    - tests/test_curated_config_apply_e2e.py
    - tests/fixtures/curated_config_v2/gsd_tables_1_16.json
    - tests/fixtures/curated_config_v2/golden/*.json (17)
decisions:
  - "graphify.enabled keeps the config-set write path (byte-identical to capability set graphify --gate in the Step 0 scratch check recorded in the 44-03 SUMMARY)"
metrics:
  tasks: 2
  commits: 2
---

# Phase 44 Plan 04: graphify flags Summary

The inventory records whether the `graphify` binary is on PATH (`project.graphify_installed`, looked up once through
`which_fn`; recommend and apply never look it up). With it, recommend plans `graphify.enabled = true` and
`graphify.auto_update = true` as `default` entries whose effects quote the installed docs
(`workflows/settings.md:457`, `references/planner-graphify-auto-update.md:9`); without it the plan carries the note
`graphify not installed: graphify.enabled and graphify.auto_update not written`, and an older inventory without the fact
says `graphify not checked; re-run inventory`. An owner `false` on `graphify.enabled` becomes a keep entry and no
`auto_update` entry is planned while it is off; an owner `false` on `graphify.auto_update` gets no entry and a note; a
workstream that inherits a root `false` gets an `owner_kept_note`. At apply, both keys sit under the owner-false guard,
and `_hold_auto_update` keeps `auto_update` unwritten unless `graphify.enabled` is true after the apply (owner-kept,
`plan-unset` or a planned false hold it), listed under `owner_kept` and on stderr. `graphify.enabled` is written first
through the existing write-order rank.

## Commits

- `367136a` feat(44-04): plan the graphify flags when graphify is installed
- `55e4cbc` test(44-04): pin the graphify note, owner values and write order

## Lane history

pi `router-env/my-coding` through the project runner, one fix-up lane per task from the start (anchors checked first,
`tmp/run-2026-11-23/anchors-44-04.md`, with the objective's guard, commit and hardcoding paragraphs and the 44-03 symbols
as committed): lane a (Task 1) ok in 330 s, lane b (Task 2) ok in 297 s; each `status=ok attempts=1`, committed once
(each fixed ruff line-length findings inside the lane before committing).

## Checks (run by the chunk agent)

- Task 1 verify (10 modules) at 367136a, then the plan verification at 55e4cbc, in pairs: defaults 41, apply_e2e 12,
  golden 15, recommend 148, apply 134, inventory 117, skills 103, plan_edit 119, ai_kit_gsd_curated_config 106,
  gsd_curated_eval 319, curated_config_e2e 21, arch 120, skill_text_history 45, arch_hardcoded_models 23: all ok.
  `test_installed_gsd_accepts_the_graphify_keys` ran (not skipped) against the checkout-local gsd-core: `ok` in a
  verbose single run under a scratch HOME.
- Every acceptance grep of both tasks printed its expected count; `workflow_defaults.py` imports only `presets`; each
  commit subject matches. The only `cli.main` call in the test module is the `inventory` helper (recommend and plan
  edits run through the no-jev helpers).
- Goldens: the lane's `tmp/p44-04/golden_diff.py` printed `17 of 17 files gained the allowed rows`, and the chunk
  agent's own check (`tmp/run-2026-11-23/c2-44/golden-check-04.py`) confirmed each golden differs from its parent only
  by the one `graphify_note`; the tables fixture gained 2 lines, none removed.
- The new `which_fn("graphify")` lookup is fake on every test path: each test that runs `inventory` passes a `which_fn`
  that answers only `node` (or the bare `graphify` in the new helper); only the live eval and smoke harness in
  tests/gsd_curated_eval.py falls back to `shutil.which` by design, and the unit tests mock `cli.main` there.
  The chunk agent read the new tests in full against the plan's assertion lists: none dropped.
- Scope: `git diff --name-only f4012ad HEAD` (the recorded plan base) lists 26 paths, all in `files_modified`.
- Gates at 55e4cbc: unit+arch under orch-guard `219/219 modules passed` (peak 7 runner processes, nothing killed);
  `make ruff`, `make pyright`, `make vulture`, `make pylint` Passed; the deferred
  `tests.test_ai_kit_gsd_curated_config_matrix` was run under the guard at the clean HEAD (35 tests ok in 162.1 s, `1/1 modules passed`);
  `make check-dogfood` after this SUMMARY.
- SKILL.md is not touched by this plan (ai-kit-gsd-curated-config SKILL.md stays 465 lines).
- Real-config audit after each lane: only host-session paths (`~/.codex` logs and models cache,
  `~/.claude/skills/synced`).

## Deviations

- Task 1 wrote `tmp/p44-04/plan-base.txt` right after its first edit instead of before it; the recorded SHA is the
  plan's real base (`f4012ad`, HEAD before the lane).
- Docstrings of `graphify_specs` and `_hold_auto_update` are shorter than the plan's wording; they keep the behaviour
  and the citations.
- Task 2 creates the workstream config file before `_mutate_config_file` (the helper reads the file first) and shares
  one setup helper across the apply tests instead of repeating the setup.
- The only existing assertion changed is the `OWNER_FALSE_KEPT` tuple in `tests/test_curated_config_defaults.py`, as
  step 4b directs.
