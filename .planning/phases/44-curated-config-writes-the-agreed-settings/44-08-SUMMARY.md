---
phase: 44-curated-config-writes-the-agreed-settings
plan: 08
subsystem: curated-config plan-checker citation and skill text
tags: [plan-check, citation, docs, skill-text, evals]
requires: [44-07]
provides:
  - "recommend.PLAN_CHECK_CITATION = {kind: plan_check_citation, key: workflow.plan_check, text: 'installed docs: gsd-core re-runs the plan checker after a review replan by default (workflows/plan-phase.md:346, :975, :1072, :1274; workflows/plan-review-convergence.md:610); workflow.plan_check is the only key; nothing written for it'}, appended to every plan's notes in build_plan; no new config key"
  - "17 goldens regenerated: each differs from the base only by the one citation note"
  - "tests: TestPlanCheckCitation (recommend), TestPlanCheckNeighboursSurvive (apply seam spy), TestInstalledPlanCheckerAnchors and TestRealApplyKeepsOwnerPlanCheck (apply_e2e: cited lines drift check, documented default and alias, real gsd-tools applies)"
  - "references/writes.md (new): defaults, profile/routing/effort, graphify, skills by role and the lens proposal, cross-AI execution, two-directory effort sync with verification statuses and stale_agents, the plan-checker citation"
  - "SKILL.md: Step 3 execution question and the one MANDATORY read line, Removals bullet keeps agent_skills lists and tier models out, Step 6 two-row effort sync and stale report, Limits effort-sync row, two NEVER bullets; README curated-config row; cascade eval reworded for the one execution question; doc-contract checks with non-vacuity twins in tests/test_curated_config_flow_text.py"
affects: [44-09, 44-10, 44-11]
key-files:
  created:
    - skills/ai-kit-gsd-curated-config/references/writes.md
  modified:
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/recommend.py
    - tests/test_curated_config_recommend.py
    - tests/fixtures/curated_config_v2/golden/*.json (17 files)
    - tests/test_curated_config_apply.py
    - tests/test_curated_config_apply_e2e.py
    - skills/ai-kit-gsd-curated-config/SKILL.md
    - README.md
    - tests/test_curated_config_flow_text.py
    - skills/ai-kit-gsd-curated-config/evals/evals.json
metrics:
  tasks: 3
  commits: 3
---

# Phase 44 Plan 08: plan-checker citation and the skill text Summary

The SPEC's dated record of the research answer holds unchanged (`## Amendments (2026-11-28, after research)` item 1
with `workflows/plan-review-convergence.md:610` and `Spawn checker again (step 10)`). gsd-core already re-runs the plan
checker after a review replan, so curated-config writes no new key: every recommend plan carries one
`plan_check_citation` note labelled `installed docs`, the preset's `workflow.plan_check: true` entry stays, and an
owner-set `false` is a `keep` entry (`kept: the owner set it false`) that a seam-spy apply never sends to config-set and
a real gsd-tools apply keeps on disk. A config with no `workflow.*` key gets only the preset's `workflow.plan_check`
(one config-set, `true`) and no `plan_review.*` or `workflow.plan_bounce`; the unplanned neighbours
`workflow.plan_bounce` and `workflow.plan_review_convergence` survive an apply unchanged. An e2e drift check reads the
installed gsd-core (`1.22.0`) and finds every cited anchor at its cited line (the 975 anchor is the whole gating
sentence), plus the documented `true` default and the `plan_checker` alias.

`references/writes.md` documents every write and note of this phase with its source, quotes the citation note whole and
names the installed version it was read from. SKILL.md points to it once from Step 3 (**MANDATORY** read line), asks the
one cross-AI execution yes/no at the header edits before any other Step 3 edit and records it with
`plan-set plan:cross-ai.exec y` or `n`, keeps `agent_skills.*` lists and `dynamic_routing.tier_models.*` values out of
the Removals families, describes the two `effort_sync` rows with `verification` and `stale_agents` in Step 6, and adds
the NEVER rules for the worktree/template keys and the approval-gated effort sync. The cascade eval now allows exactly
that one execution question, in the same commit as the Step 3 text.

## SKILL.md counts

- `skills/ai-kit-gsd-curated-config/SKILL.md`: before (ec8c675) file 465 lines, body 461 lines, 5139 words; after
  (b579be4) file 480 lines, body 476 lines, 5361 words (cap 485; seven numbered steps kept).
- Growth kept to the minimum: the Step 6 block is five lines instead of the plan's seven (same contract phrases, the
  detail lives in `references/writes.md`), per the orchestrator's rule for this run; every other SKILL.md edit is the
  plan's text.

## Commits

- `ebc871f` feat(44-08): cite the plan checker re-run in every plan
- `65a97b2` test(44-08): pin the owner plan check, its neighbours and the cited lines
- `b579be4` docs(44-08): document the writes, the effort sync rows and the plan-checker citation

## Lane history

pi `router-env/my-coding` through the project runner, one fix-up lane per task from the start (anchors checked first,
then re-checked after 44-07, `tmp/run-2026-11-23/anchors-44-08.md`; plan base ec8c675 written by the chunk agent):
lane a (Task 1) ok in 220 s, lane b (Task 2) ok in 281 s, lane c (Task 3) ok in 338 s; each `status=ok attempts=1`,
committed once (each fixed ruff findings before committing). The runner's `outside_plan_files` finding on each lane
names the lanes' scratch scripts under `tmp/p44-08/` only; the committed scope is clean.

## Checks (run by the chunk agent)

- Every acceptance grep of the three tasks printed its expected count (Task 1: 1/1/1/3/17 files/1, `golden_diff.py`
  printed `ok 17`; Task 2: 1/2/1/1/1/4/1; Task 3: 7/0/1/1/1, 480 lines, 1/2/4/0/2/0/0/0/2/3).
- Report run of apply and apply_e2e: apply 143 tests, apply_e2e 17 tests (13 before), both `rc 0`, `skips []`, so the
  four new e2e tests ran; apply_e2e `ok in 28.0s` (under the 34 s refresh line, `E2E_RECORDED_SECS` stays).
- Plan verification at b579be4, in pairs: recommend 151, golden 15, plan_edit 119, apply 143, apply_e2e 17,
  flow_text 50, cross_ai_docs_text 40, skill_text_history 45, skill_evals_shape 6, arch 120, arch_hardcoded_models 23:
  all ok.
- The chunk agent read the three diffs against the plan: no assertion dropped; removed lines are only the lines the
  plan replaces (the SKILL.md Step 3 line, the two Removals lines and the Limits row, the README row, the cascade eval's
  expected output and assertion, the flow-text import line). Literal claims of `writes.md` spot-checked against the
  code (`routing uses the tier models already in the config`, `graphify not checked; re-run inventory`,
  `config changed since the inventory; re-run inventory and recommend`, `owner_kept_note`, `classify-skills --cwd`,
  `effort decided by`, `W025`) and the installed docs (`references/planning-config.md:39` holds the default branch
  template).
- Scope: `git diff --name-only ec8c675 HEAD` lists 26 paths, all in `files_modified`.
- Gates at b579be4: unit+arch under orch-guard `219/219 modules passed` (peak 8 runner processes, nothing killed);
  `make ruff`, `make pyright`, `make vulture`, `make pylint` Passed; the deferred
  `tests.test_ai_kit_gsd_curated_config_matrix` (commit hooks deferred it to push) run under the guard at the clean
  HEAD: 35 tests ok in 163.1 s, `1/1 modules passed`; `make check-dogfood` after this SUMMARY.
- Real-config audit after each lane: host-session paths only (`~/.codex` logs and models cache,
  `~/.claude/skills/synced`, `~/.claude/daemon.status.json`).

## Deviations

- Step 6 of SKILL.md carries five lines instead of the plan's seven (orchestrator rule: minimum SKILL.md growth; the
  doc contract's seven phrases are all present and `test_step6_names_both_rows_and_the_report` passes).
- The SPEC record greps of Task 1 ran after the lane's first edit, not before; the SPEC was not modified.
- The plan's two Removals replacement lines are longer than 100 columns, as the plan wrote them (line-neutral edit).
- The SKILL.md change makes the skill's judged digest stale by design until the judge loop.
