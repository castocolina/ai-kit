---
phase: 43-curated-config-reads-docs-at-the-installed-tag
plan: 05
subsystem: curated-config plan header edits (plan_header.py, plan_edit.py, cli.py)
tags: [plan-set, header-edit, rigor, profile, cross-ai, carry-over]
requires: [43-04]
provides:
  - "`plan-set plan:rigor|plan:profile|plan:cross-ai.review|plan:cross-ai.exec <value>`: rebuild the plan with `recommend.build_plan` from the same inventory and the stored header with one value changed; prints `{key, op: header, plan, warnings}`"
  - "carry-over: every plan-set decision re-applied through `plan_edit.plan_set` (a missing key is recreated), every plan-unset decision through `plan_edit.plan_unset` only when the rebuilt plan holds the key; each named kept, dropped (with the reason) or replaced (the entry the header key decides); with exec `n` the replayed `manager.flags.execute`, `workflow.cross_ai_command`, `workflow.cross_ai_timeout` are stripped and named replaced; user runner choices named `reopened ...`"
  - "`plan-unset plan:<key>` exits 2 (`header keys take plan-set <key> <value>`); bad values and unknown `plan:` keys exit 2, bytes unchanged; a stale inventory digest is refused by the shared loader and by `rebuild`"
  - "`recommend` summary JSON gains `profile`, `rigor`, `cross_ai` (review and exec answers with `defaulted`)"
  - "public `plan_edit.USER_WHY`, `plan_edit.UNSET_WHY`, `plan_edit.strip_execution_deps` (renames, values and body unchanged)"
affects: [43-07]
key-files:
  created:
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/plan_header.py
  modified:
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/plan_edit.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/cli.py
    - tests/test_curated_config_plan_edit.py
    - tests/test_curated_config_recommend.py
decisions:
  - "none beyond the plan; docstrings shortened to fit the line limit"
metrics:
  tasks: 3
  commits: 3
---

# Phase 43 Plan 05: plan header edits Summary

`plan-set` takes four header pseudo-keys. A header edit rebuilds the whole plan from the same inventory with one header
value changed (`rigorous` stays reachable as `plan:rigor rigorous`; `plan:cross-ai.exec y` turns cross-AI execution on
where it defaults off), re-applies the owner's earlier `plan-set` and `plan-unset` decisions through the edit functions
(so every refusal runs again), and names each decision kept, dropped or replaced. The CLI writes the plan atomically
through the extracted `_write_edited_plan`. `recommend` prints the header it built, so the plan review shows the derived
defaults.

## Commits

- `54a2d6f` feat(43-05): plan-set header keys rebuild the plan and keep user decisions
- `720a3e2` feat(43-05): recommend summary shows the plan header; header keys pinned
- `2ae3cbe` test(43-05): header edit refusals, stale inventory and reopened runner choices

## Checks (run by the chunk agent)

- Every acceptance line of Tasks 1-3 (`USER_WHY`/`UNSET_WHY`/`strip_execution_deps` public, no underscore names left,
  `HEADER_KEYS`, `GOVERNED_KEYS`, `rebuild`, no `cli` import in plan_header.py, `"op": "header"`, the plan-unset
  refusal, `_write_edited_plan`, `TestHeaderEdits` with 6 + 4 + 7 named tests, the three summary keys, the recommend
  assertion, `tmp/p43-05/plan-base.txt` = 71897d4).
- `tests.test_curated_config_plan_edit` 107 tests, `tests.test_curated_config_recommend` 139,
  `tests.test_curated_config_golden` 15, `tests.test_curated_config_followups` 32, `tests.test_curated_config_apply` 119,
  `tests.test_gsd_curated_eval` 319, `tests.test_arch` 120, `tests.test_arch_hardcoded_models` 23,
  `tests.test_skill_text_history` 45, `tests.test_gate_scope` 62: all ok.
- unit + arch under orch-guard: 215/215 modules passed, peak 7 runner processes, nothing killed.
- Deferred e2e (the Task 1 and Task 2 lanes reported their commit hooks deferring it to push; it is the only e2e
  module over the 60 s commit budget in `E2E_RECORDED_SECS`), run at a clean HEAD under orch-guard:
  `tests.test_ai_kit_gsd_curated_config_matrix` ok, 35 tests, 1/1 modules passed (149.6 s).
- `make ruff`, `make pyright`, `make vulture`, `make pylint`, `make check-dogfood`: exit 0 each.
- Scope: `git diff --name-only 71897d4..HEAD` prints exactly the five `files_modified` paths;
  `tests/fixtures/no_hardcoded_models_baseline.json` unchanged.
- SKILL.md: none changed (ai-kit-gsd-curated-config SKILL.md 420 lines, 4665 words before and after).

## For plan 43-07 (Step 3 wording)

A header edit re-applies every `plan-set` decision whether or not the rebuilt plan holds the key (a Step 2
`plan-set git.base_branch <name>` is kept: `kept your decision for git.base_branch`), and a `plan-unset` decision only
when the rebuilt plan holds the key. `dropped your decision for <key>: <reason>` is a refused decision or an unset of a
missing key; Step 3 re-runs a dropped edit the owner still wants. `replaced your decision for <key>: <header key>
<value> decides it now` is the header edit taking over the entry it decides (with execution off, also each replayed
`manager.flags.execute`, `workflow.cross_ai_command` or `workflow.cross_ai_timeout`, named with `plan:cross-ai.exec n`);
Step 3 relays it and never re-runs it. `plan:cross-ai.exec y` turns cross-AI execution on where it defaults off (no
re-run of `recommend`). `reopened ...` lines name runner choices to pick again.

## Deviations

- None in behaviour. Each task ran as its own lane from the plan's task text (anchors checked first,
  `tmp/run-2026-11-23/anchors-43-05.md`).
