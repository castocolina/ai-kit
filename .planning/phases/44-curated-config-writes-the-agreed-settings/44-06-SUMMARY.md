---
phase: 44-curated-config-writes-the-agreed-settings
plan: 06
subsystem: curated-config lens proposal
tags: [skills, lenses, eligibility, plugin-runtime, frontend]
requires: [44-05]
provides:
  - "roles.PLUGIN_SKILL_HOSTS = (\"claude\",) (the skill scan reads plugin skills for claude only; other runtimes unverified)"
  - "skill_wiring: pickable field (default None) on RoleInputs, MergeLimits, _Lookup, _MergeCtx; LENS_ROLES = (review_lens, ui_lens); UI_ONLY_SKILLS = (impeccable,); PLUGIN_TEXT, NO_UI_TEXT, KEPT_UI_TEXT; LensGate(runtime, frontend); eligible_names(rows, gate) -> (frozenset, lens notes); lens_proposal(rows, agent_skills, seed_order, gate) -> WiringResult; note kind lens_note"
  - "recommend: _skill_runtime(ctx) (host when the plan writes runtime, else the project config runtime, else the host; never a user default), _skill_gate(ctx); _role_wiring filters the role pick and family adds by eligible_names, takes the lens adds from lens_proposal, shown = shown_names & pickable; _skills_layer passes the excluded names to skills.resolve(..., blocked)"
  - "skills.resolve(affinity, inv, facts, rigor, blocked=frozenset()): a blocked name takes no cap slot"
  - "plan_io.PLUGIN_RUNTIME_CAUSE, _added_plugins, plugin_runtime_problem(plan, inv); apply.preflight refuses dry run and apply with the skipped-skill fix text"
  - "fixture tests/fixtures/curated_config_v2/lens_wiring_ai_kit.json (synthetic copy of ai-kit's 32-agent agent_skills block and a claude host's lens skills, no UI)"
affects: [44-08, 44-10, 44-11]
key-files:
  created:
    - tests/fixtures/curated_config_v2/lens_wiring_ai_kit.json
  modified:
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/roles.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/skill_wiring.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/recommend.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/skills.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/plan_io.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/apply.py
    - tests/test_curated_config_skills.py
    - tests/test_curated_config_apply.py
metrics:
  tasks: 3
  commits: 3
---

# Phase 44 Plan 06: lens proposal Summary

One eligibility rule, `skill_wiring.eligible_names(rows, LensGate(runtime, frontend))`, decides what may be newly added:
a plugin skill only when the runtime loads plugin skills (`roles.PLUGIN_SKILL_HOSTS`, claude only, other runtimes
unverified), a UI lens (role `ui_lens`, or `impeccable` whatever its sorted role) only on a UI project. It filters the
candidates before the role pick (a blocked plugin lens falls back to the next eligible lens of the role), every family
candidate before the rigor cap (`skills.resolve(..., blocked)`), every family add at the merge, and every
`skill_proposal` note; current items are never filtered. Each excluded skill gets a `lens_note`.

The runtime is the one GSD resolves the plan's skills with (`recommend._skill_runtime`): the host when the plan writes
`runtime` (opencode, codex), else the existing project config's `runtime`, else the host; a user-default `runtime` never
decides it.

`skill_wiring.lens_proposal(rows, agent_skills, seed_order, gate)` returns the review_lens and ui_lens slice of the role
assignments over the eligible skills, as the difference to the current wiring (adds only); a ui lens already wired on a
project without UI stays in its list and is reported. Recommend over the synthetic copy of ai-kit's own wiring adds no
role-table item and keeps every current item in order (the lens agents' lists, which hold a path item, are keep rows).

Apply's preflight re-checks every newly added plugin skill (a planned `agent_skills.*` name whose located row is a
plugin and whose reference the inventory's recorded list does not hold) against the plan's final runtime (its `runtime`
entry, else the recorded project `runtime`, else the plan host) and refuses dry run and apply with the skipped-skill fix
text, for example `agent_skills.gsd-plan-checker: gsd-core would skip ponytail (plugin skills load on claude only
(unverified on codex)); fix: plan-set ...`.

Lens note texts: `<name>: a plugin skill; not proposed: plugin skills load on claude only (unverified on <runtime>)`;
`<name>: a UI lens; not proposed: the project has no UI (frontend detection)`; `<name> kept for <agent>: the project has
no UI, and a wired lens is never removed`.

## Family additions on the ai-kit fixture

From the lane's `tmp/p44-06/fixture_adds.sh` (recommend plus `apply.diff_entries` over the fixture):

- `agent_skills.gsd-code-fixer`: `global:ponytail:ponytail`, `global:reducing-entropy`
- `agent_skills.gsd-verifier`: `global:ponytail:ponytail-debt`

Both are family skills the shipped `skill_affinity.json` wires to that agent (`test_ai_kit_wiring_adds_no_role_item`
asserts it per agent); no role-table item is added anywhere. So on ai-kit's own wiring the lens proposal and the
role-table adds are empty, but the full plan is not an empty change: it adds these family skills (SPEC amendment 11
allows listed family additions; the owner may overrule that reading of amendment 6's "empty change").

## Commits

- `d916733` feat(44-06): propose the lens wiring from the skills present
- `be94176` test(44-06): pin the lens gates and kept lenses
- `9da8a00` feat(44-06): refuse plugin skills the plan's final runtime cannot load

## Lane history

pi `router-env/my-coding` through the project runner, one fix-up lane per task from the start (anchors checked first at
f6a92e2, `tmp/run-2026-11-23/anchors-44-06.md`): lane a (Task 1) ok in 392 s, lane b (Task 2) ok in 275 s, lane c
(Task 3) ok in 204 s; each `status=ok attempts=1`, committed once (lane a fixed two ruff line-length findings and one
pylint locals finding before committing; lane b one line length).

## Checks (run by the chunk agent)

- Plan verification at 9da8a00, in pairs: skills 149, golden 15, recommend 148, apply 141, plan_edit 119, defaults 41,
  ai_kit_gsd_curated_config 106, arch 120, arch_hardcoded_models 23, skill_text_history 45, plus inventory 117,
  gsd_curated_eval 319, curated_config_e2e 21 and curated_config_apply_e2e 12 (preflight changed): all ok.
- Every acceptance grep of the three tasks printed its expected count (`pickable: frozenset | None = None` 4, fixture
  `"gsd-` lines 32, `blocked: frozenset = frozenset()` 2); `skill_wiring.py` still has two import lines; no golden changed
  (`git diff --name-only HEAD~1..HEAD -- tests/fixtures/curated_config_v2/golden` after Task 1 printed nothing).
- The chunk agent read the Task 1, Task 2 and Task 3 test diffs against the plan's assertion lists (Task 3: code 2 in
  both subtests with the exact stderr text and no config-set, `None` with and without the claude runtime edit, the
  recorded reference in both directions): none dropped. No existing
  line was removed by Tasks 2 and 3; Task 1 replaced only the `_role_wiring` body and the three lines the plan edits
  (`_first_present` condition, `_Lookup` and `_MergeCtx` calls, `_planned` return, the `resolve` docstring).
- Scope: `git diff --name-only f6a92e2 HEAD` (the plan base) lists 9 paths, all in `files_modified`.
- Gates at 9da8a00: unit+arch under orch-guard `219/219 modules passed` (peak 7 runner processes, nothing killed);
  `make ruff`, `make pyright`, `make vulture`, `make pylint` Passed; the deferred
  `tests.test_ai_kit_gsd_curated_config_matrix` (the only curated-config e2e module over the 60 s commit budget in
  `E2E_RECORDED_SECS`; apply_e2e and curated_config_e2e run at commit) was run under the guard at the
  clean HEAD: 35 tests ok in 163.3 s, `1/1 modules passed`; `make check-dogfood` after this SUMMARY.
- The family additions above were reproduced by the chunk agent's own script
  (`tmp/run-2026-11-23/c3-44/fixture-adds.py`, scratch HOME removed at exit): the same two rows.
- SKILL.md is not touched by this plan (ai-kit-gsd-curated-config SKILL.md stays 465 lines, body 461 lines).
- Real-config audit after each lane: only host-session paths (`~/.codex` logs and models cache,
  `~/.claude/skills/synced`).

## Deviations

- `test_ai_kit_wiring_adds_no_role_item` reads the project-brief item from the fixture (`gsd-executor`'s second item)
  instead of repeating the `.planning/...` literal in test code (the arch planning-path rule); the proof is unchanged.
- `_planned` filters the family adds through a local list, and `_role_wiring` builds `RoleInputs` inline (line length
  and pylint's local cap); behaviour is as the plan states. Docstrings are shorter than the plan's wording.
