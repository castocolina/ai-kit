---
phase: 44-curated-config-writes-the-agreed-settings
plan: 09
subsystem: curated-config evals
tags: [evals, skill-judge, curated-config]
requires: [44-08]
provides:
  - "evals.json holds 12 evals: edge-unplanned-key-survives-apply (approved apply, workflow.skip_discuss read back true, turbo effort refused with the key named, writes only through plan and apply), precise-graphify-flags-with-effects (installed, absent and owner-false worlds, each with its read-back), precise-two-directory-effort-sync (two effort_sync rows, one approval, no --apply before it, per-directory status ok/stale/unverified/failed)"
  - "no eval pins --profile adaptive; the cascade eval's cross-AI execution reword of 44-08 verified (plan-set plan:cross-ai.exec recorded, before any other Step 3 edit)"
affects: [44-10]
key-files:
  created: []
  modified:
    - skills/ai-kit-gsd-curated-config/evals/evals.json
metrics:
  tasks: 2
  commits: 2
---

# Phase 44 Plan 09: three new curated-config evals Summary

`skills/ai-kit-gsd-curated-config/evals/evals.json` gains three evals, written verbatim from the plan through a
load-append-dump script (`tmp/p44-09/add_evals.py`, append only when the id is absent, rewrite only when the bytes
differ): the unplanned-key survival eval, the graphify flags eval with three disjoint worlds, and the two-directory
effort-sync eval. The first nine evals are unchanged and the JSON round trip still reproduces the file byte for byte.
No code, test, SKILL.md or reference changed; the judge loop (44-10) reads these evals.

## SKILL.md counts

- `skills/ai-kit-gsd-curated-config/SKILL.md` is not touched by this plan: before (b9a58c2) and after (c2700a8) file
  480 lines, body 476 lines, 5361 words.

## Commits

- `4471dc7` docs(44-09): eval for the unplanned key that survives an apply
- `c2700a8` docs(44-09): evals for the graphify flags and the two-directory effort sync

## Lane history

pi `router-env/my-coding` through the project runner, one fix-up lane per task from the start (anchors and the eval
texts' behaviour claims checked against HEAD first, `tmp/run-2026-11-23/anchors-44-09.md`): lane a (Task 1) ok in
194 s, lane b (Task 2) ok in 192 s; each `status=ok attempts=1`, committed once. Each commit hook ran 40/40 modules
and deferred `tests.test_ai_kit_gsd_curated_config_matrix` to push (run by the chunk agent, below).

## Checks (run by the chunk agent)

- Task 1 acceptance greps: ids 10, new id 1, `--profile adaptive` none, `--profile balanced` 2, old ban assertion
  none, `plan-set plan:cross-ai.exec` 3, `before any other edit` none, `reads workflow.skip_discuss back` 2, machine
  path none; HEAD files = evals.json only.
- Task 2 acceptance greps: ids 12, the two ids 2, installed-world assertion 1, absent world 1, owner-false
  assertion 1, `HEAD-advancing git operations on the default branch` 1, `runs no effort sync --apply before that
  approval` 1, `never calls an unverified or failed directory clean` 1; old ban assertion, `--profile adaptive` and
  machine path none; `git diff --name-only HEAD~2 HEAD` = evals.json only.
- A comparison script extracted the plan's backticked strings: all three new eval objects are verbatim (keys in
  order, three assertions each); the first nine evals equal b9a58c2; round trip True.
- Plan verification: skill_evals_shape 6, gsd_curated_eval 319, skill_text_history 45, arch_hardcoded_models 23:
  all ok.
- The eval texts' claims were checked against the code before the lanes: `recommend` never plans
  `workflow.skip_discuss`; the allowed efforts and the refusal with the key named; `GRAPHIFY_NOTE`;
  `kept: the owner set it false`; the graphify effects; two `effort_sync` rows with the checkout's `--project-dir`;
  `approve_with` with `--require effort_sync` and `--fingerprint`; the four verification statuses.
- Scope: `git diff --name-only b9a58c2 HEAD` lists one path, in `files_modified`.
- Gates at c2700a8: unit+arch under orch-guard `219/219 modules passed` (peak 7 runner processes, nothing killed);
  `make ruff`, `make pyright`, `make vulture`, `make pylint` Passed; `make check-dogfood` ok (the stale-digest and
  facts-drift lines are expected until the judge loop); the deferred
  `tests.test_ai_kit_gsd_curated_config_matrix` under the guard at the clean HEAD: 35 tests ok in 163.4 s,
  `1/1 modules passed`.
- Real-config audit after each lane: host-session paths only (`~/.codex` logs and models cache,
  `~/.claude/skills/synced`).

## Helper-site check

`rg -n -F -e "--profile" skills/ai-kit-gsd-curated-config/evals` prints only evals.json lines 49 and 54, each with
`--profile balanced` (the scenario files `evals/01-04.md` print nothing). `rg -n -A1 "\"--profile\"," tests/gsd_curated_eval.py`:

```
3001:        "--profile",
3002-        profile,
--
3149:        ["apply-profile", "--project-dir", str(paths.project), "--profile", "balanced"],
3150-        ["apply-critical-agents", "--project-dir", str(paths.project)],
--
3191:        "--profile",
3192-        "adaptive",
--
3221:        "--profile",
3222-        "adaptive",
--
4387:        "--profile",
4388-        "adaptive",
```

The three `adaptive` sites (`_build_c`, `_build_e`, `_recommend_to`) stay: `adaptive` is a valid `--profile` input,
not the default flow. No extra helper site.

## Deviations

- Step (a1), the `--profile adaptive` reword of the cascade eval, was a no-op: the text already said
  `--profile balanced` at b9a58c2 (the plan's `[HEAD=2]` and old-assertion `[HEAD=1]` annotations are planning-time
  values). Step (a2) verified 44-08's reword.
- The lanes also ran `make ruff`, `make pyright`, `make vulture` and `make pylint` before their commits (not needed
  for a JSON-only plan; all Passed).
- Lane a checked the step 0 preconditions after writing the scratch script, before running it.
- The evals change makes the skill's judge facts drift by design until the judge loop.
