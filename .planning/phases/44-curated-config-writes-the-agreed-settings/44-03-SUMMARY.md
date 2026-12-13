---
phase: 44-curated-config-writes-the-agreed-settings
plan: 03
subsystem: curated-config workflow defaults, owner choices and the claude_md_path check
tags: [workflow-defaults, owner-false, ui-detection, claude-md-path, workstream]
requires: [44-02]
provides:
  - "workflow_defaults: LABEL_INSTALLED, LABEL_SEED, LABEL_UNVERIFIED, DEFAULTS_SOURCE, RESPONSE_LANGUAGE, GSD_PHASE_BRANCH_TEMPLATE, AGENTS_MD_PATH, WORKTREES_NOTE, PRESET_EFFECTS; defaults_layer(project, existing, root_values=None) -> (specs, notes) (44-04 appends the graphify specs before its final return); note kinds claude_md_note, branch_template_note, worktrees_note"
  - "recommend: _defaults_layer in _LAYERS after _preset_layer; _UI_KEYS; OWNER_FALSE_KEPT = (workflow.plan_check, graphify.enabled), OWNER_FALSE_WHY, OWNER_FALSE_INHERITED, _owner_false_kept(entries, root_values) in build_plan (note kind owner_kept_note)"
  - "presets: UI flags mirror project.frontend in every rigor; PROBED_EXTRA_KEYS + response_language, claude_md_path, git.branching_strategy; effective_value(values, root_values, key)"
  - "inventory: PROJECT_CONFIG_KEYS + git, graphify, phase_branch_template, response_language; _root_values(project_dir, path); existing_config.root_values for a workstream config only"
  - "apply: _owner_false_at_apply (reads recommend.OWNER_FALSE_KEPT, seen values from the inventory), _root_live, diff_entries(plan, live, inv, *, live_root=None), report owner_kept + stderr note; _entry_value_problem(entry, project_dir) re-checks claude_md_path"
  - "claude_md_detect.claude_md_problem(project_dir, value, isfile_fn) decides instruction_files, the plan-set refusal (force-immune) and the apply preflight; plan_io.project_dir_of(inv); plan_edit._value_refusal(call, key, value)"
  - "tests/test_curated_config_defaults.py (new, 26 tests): TestDefaultsTracer, TestUiFlagsAndOwnerChoices, TestClaudeMdPathRefusal; helpers AGENTS, notes_of (44-04 extends it)"
affects: [44-04, 44-08, 44-10, 44-11]
key-files:
  created:
    - tests/test_curated_config_defaults.py
  modified:
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/workflow_defaults.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/recommend.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/presets.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/inventory.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/apply.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/claude_md_detect.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/project_facts.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/plan_io.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/plan_edit.py
    - tests/test_curated_config_recommend.py
    - tests/test_curated_config_apply.py
    - tests/fixtures/curated_config_v2/gsd_tables_1_16.json
    - tests/fixtures/curated_config_v2/golden/*.json (17)
    - Makefile
    - .pre-commit-config.yaml
decisions:
  - "Capability-owned keys (workflow.ui_phase, workflow.ui_review, intel.enabled, graphify.enabled) keep the config-set write path: config-set and capability set <owner> --gate gave byte-identical config.json files, the same exit code and no other file change in 16 scratch-project cases (root config, gates only)"
metrics:
  tasks: 3
  commits: 3
---

# Phase 44 Plan 03: workflow defaults, owner choices and the claude_md_path check Summary

Every recommend plan now carries `response_language = "English"`, `git.branching_strategy = "phase"` and, when the
project has a regular `AGENTS.md`, `claude_md_path = "./AGENTS.md"`, each with source `default` and an effect led by
`installed docs:` or `ai-kit seed:` with the cited file and line. Notes say what is never written: `workflow.use_worktrees`
(both GSD cases), a custom branch template that differs from GSD's default (read flat before nested, workstream file
before root config), and a missing `AGENTS.md`. The UI flags follow the UI detection in every rigor, and the UI flags and
`intel.enabled` carry installed-docs effects. An owner `false` on `workflow.plan_check` or `graphify.enabled` becomes a
keep entry; a workstream that inherits a root `false` gets a note instead of a write; apply keeps a `false` that appears
after the inventory or in a created config, lists it under `owner_kept` and prints it on stderr. A `claude_md_path` that
is not a regular file inside the project is refused by `plan-set` (also forced) and by apply's preflight.

## Commits

- `d1d3ebd` feat(44-03): write the workflow defaults as labelled plan entries
- `50caf1c` feat(44-03): mirror the UI detection in every rigor and keep an owner false
- `335eec1` feat(44-03): refuse a claude_md_path that is not a file in the project

## Lane history

pi `router-env/my-coding` through the project runner, one fix-up lane per task from the start (anchors checked first,
`tmp/run-2026-11-23/anchors-44-03.md`, with the objective's guard, commit, hardcoding and golden-refresh paragraphs):
lane a (Task 1) ok in 525 s, lane b (Task 2) ok in 360 s, lane c (Task 3) ok in 250 s; each `status=ok attempts=1`,
committed once (each lane fixed ruff findings, and lane c also a pyright finding, inside the lane before committing).

## Checks (run by the chunk agent)

- Step 0 (before the lanes): `tmp/run-2026-11-23/c2-44/capability-equivalence.md`: 16 cases (two base configs, four
  keys, true and false), config-set and capability set byte-identical, rc 0 and 0, no other file and no scratch-HOME write.
- Per task: Task 1 verify (11 modules), Task 2 verify (7 modules), then the plan verification at 335eec1, in pairs:
  defaults 26, recommend 148, golden 15, apply 134, plan_edit 119, cascade 23, ai_kit_gsd_curated_config 106,
  gsd_curated_eval 319, gate_scope 62, arch 120, skill_text_history 45, curated_config_e2e 21, inventory 117,
  apply_e2e 11, arch_hardcoded_models 23: all ok.
- Every acceptance grep of the three tasks printed its expected count; each commit subject matches; no `cli.main` call in
  the new test module (recommend and plan-set run through the no-jev helpers).
- Scope: `git diff --name-only 9c21a56 HEAD` lists 32 paths, all in `files_modified`.
- Goldens: one golden diff read per task, diffstat uniform across the 17 files: Task 1 adds the three default rows and
  the worktrees note (+32 lines each; every golden project has an AGENTS.md); Task 2 changes the UI values and whys
  and adds the three effects.
- Gates at 335eec1: unit+arch under orch-guard `219/219 modules passed` (peak 8 runner processes, nothing killed);
  `make ruff`, `make pyright`, `make vulture`, `make pylint` Passed; the commit hooks deferred
  `tests.test_ai_kit_gsd_curated_config_matrix` to push and the chunk agent ran it under the guard at the clean HEAD
  (35 tests ok in 161.9 s, `1/1 modules passed`); `make check-dogfood` after this SUMMARY.
- SKILL.md is not touched by this plan (ai-kit-gsd-curated-config SKILL.md stays 465 lines).
- Real-config audit after each lane: only host-session paths (`~/.codex` logs and models cache,
  `~/.claude/skills/synced`).

## Deviations

- `_mutate_config_file` in tests/test_curated_config_apply.py reads the file first and does not create a missing file
  (the plan said it does): the new tests create the folder and write `{}` before calling it.
- Several new docstrings are shorter than the plan's wording (same behaviour); `_value_refusal` keeps its model-id check
  and its docstring names it beside the new `claude_md_path` refusal.
- `test_plan_set_refuses_without_a_project_root` passes `lambda _key, value: str(value)` as the encoder (the plan's
  identity lambda did not match the declared return type for pyright).
- `tmp/p44-02/add_keys.py` was gone; `tmp/p44-03/add_keys.py` was written anew with the same shape (44-04 reuses it).
- Existing assertions changed, each as the plan directs: `test_encoder_refusal` now targets the `response_language` row
  and also asserts `would be re-typed by config-set`; `_EXPECTED_PRESETS` mvp and rigorous `workflow.ui_review` rows
  became `frontend`; `ALLOWED_RELATIVE_IMPORTS` and the import-check module tuple gained `workflow_defaults`.
