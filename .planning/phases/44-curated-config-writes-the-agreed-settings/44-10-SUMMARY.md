---
phase: 44-curated-config-writes-the-agreed-settings
plan: 10
subsystem: judge
tags: [skill-judge, loop-44, jdg-04, referee-one, referee-three, ping-lanes]
requires: [44-09]
provides:
  - "Loop 44 records for ai-kit-gsd-curated-config (3 rounds, the cap); REJUDGE.md and facts.json regenerated"
  - "The curated-config skill meets the AGENTS.md bar with no regression beyond judge variation (closing gate) in all three rounds; round 1's one high, round 2's three highs and round 3's two highs fixed under the no-rejudge rule; grade A missed (B 84.0)"
affects: [44-11]
key-files:
  created:
    - .planning/judge/loops/44.json
    - .planning/judge/verdicts/44/
  modified:
    - .planning/judge/REJUDGE.md
    - .planning/judge/facts.json
    - skills/ai-kit-gsd-curated-config/SKILL.md
    - skills/ai-kit-gsd-curated-config/references/docs-and-cascade.md
    - skills/ai-kit-gsd-curated-config/references/writes.md
    - tests/test_curated_config_flow_text.py
requirements-completed: []
duration: 30min
completed: 2026-11-29
executor: "orchestrator delegate in the main checkout (cross_ai false); judge lanes opencode router-env/my-referee-one and router-env/my-referee-three (pool) through the project runner; no native substitute needed; fix edits and commits by the delegate"
---

# Phase 44 Plan 10: Loop 44 skill-judge loop

Commits: facts refresh `a2b1dd6` (before the round); records r1 `e755e43`; fix r1 `37e5be4`; records r2 `5ac7697`; fix r2 `f8dce83`; records r3 `17cc4d8`; fix r3 `8c8959e`.

## Judged set

`tmp/judge-44/judged.py` (`judged self-check: ok`, including the empty-set and unchanged-spec-config cases), base `f0816d2^` (the parent of the commit that added 44-01-PLAN.md): `changed: ai-kit-gsd-curated-config`; fact-only: none. `judged-decisions.txt`: `ai-kit-gsd-curated-config judged: SKILL.md changed`. No roster edit. Drivers copied from `tmp/judge-43/` (49 names) by `copy_drivers.py` with the two policy rewrites (a count of 1 goes to the owner; the real-config snapshot is taken before each ping): zero `collision:` lines, `pool sites: ok`; `inventory: ok 44 local 2 shared`; `compile: ok`; `gate self-test: ok`; `pool policy self-test: ok`; `seat self-check: ok`. Reviewed SHA `787463a` (code review and ponytail review of the phase with fix chunks f1-44 and f2-44). HEAD moved once before the round, by `a2b1dd6` (`.planning/judge/REJUDGE.md` and `facts.json` only; see Stale-digest notes), and round 1 was staged and pinned at `a2b1dd6`.

## Loop 44 bar results

| Skill | Round | Worst percent | Grade | Bar | Prior base | Regression line | Findings (crit+imp+high) | decide.py row | Outcome | Fix commit |
|---|---|---|---|---|---|---|---|---|---|---|
| ai-kit-gsd-curated-config | 1 | gate worst 85.6 (referee-one), lowest 84.0 (referee-three) | B | met: grade B or better | 84.8 (loop 43 r2) | lowest -0.8, no regression (gate and `regression.py` agree) | 1 (referee-one 1) | fix | bar met, then fixed under the no-rejudge rule | `37e5be4` |
| ai-kit-gsd-curated-config | 2 | gate worst 84.0 (referee-one), lowest 84.0 | B | met: grade B or better | 84.8 (loop 43 r2) | lowest -0.8, no regression (gate and `regression.py` agree) | 3 (referee-one 3) | fix | bar met, then fixed under the no-rejudge rule | `f8dce83` |
| ai-kit-gsd-curated-config | 3 | gate worst 84.8 (referee-one), lowest 84.0 (referee-three) | B | met: grade B or better | 84.8 (loop 43 r2) | lowest -0.8, no regression (gate and `regression.py` agree) | 2 (referee-one 2) | fix | bar met, then fixed under the no-rejudge rule (last round) | `8c8959e` |

Per round (percent, grade, critical/high): r1 referee-one B 85.6 (0/1), referee-three B 84.0 (0/0); 1 -> fix. r2 referee-one B 84.0 (0/3), referee-three B 86.4 (0/0); 3 -> fix. r3 referee-one B 84.8 (0/2), referee-three B 84.0 (0/0); 2 -> fix.

Count rule: `judge_loop.py count` gave 2 (no count-1 path, no re-count).

Missed A: `p44-10 missed A: ai-kit-gsd-curated-config B 84.0` in all three rounds (both judges at B; target A not reached, the bar result stands).

## Loop 44 facts for the verifier

- The judges scored the skill text and its evals as transcript-assessed text, never executed runs. The behavioural evidence is `tests/test_curated_config_apply.py`, `tests/test_curated_config_plan_edit.py`, `tests/test_curated_config_recommend.py`, `tests/test_curated_config_effort_jev.py`, `tests/test_curated_config_defaults.py`, `tests/test_curated_config_skills.py`, `tests/test_curated_config_followups.py`, `tests/test_curated_config_flow_text.py` and `tests/test_curated_config_apply_e2e.py`, run by plan 44-11's `make test` (the unit modules passed in this plan's unit+arch run, 219/219; `apply_e2e` passed in the fix commit's hook).
- Judge runtime: `.planning/config.json` `review.reviewer_instances` gives referee-one and referee-three the `cli` `opencode`; `lanes.py judges` printed exactly `opencode:router-env/my-referee-one` and `opencode:router-env/my-referee-three`.
- Legacy retry gate before the ping: `legacy retry: none`. Referee ping before round 1 (`ai-kit-spec.py ping-lanes` through `ping_round.py 1`, keys `judge-referee-one`, `judge-referee-three`): `ping judge-referee-one: ok`, `ping judge-referee-three: ok`; ping exit 0; runner state 0 files; launch gate `pool: launch`, `three: lane`.
- Probes: both usable; pool 44 = referee-one + referee-three; `pool identity: ok`; `loop record: ok`; `pool check (before)/(after)`: ok; `evals gate: ok`; `tests.test_skill_evals_shape` ok; post-probe audit clean (mtime unchanged, HEAD equal to `head.txt`, porcelain empty).
- Lanes: both ok on the first attempt; `seat_state.py` both seats `done`; no relaunch, no substitute; `three_once.py` exit 0 (slot 1).
- Frozen tree: HEAD equalled `head.txt` (`a2b1dd6`) and no tracked file changed from the launch until `check.py`, `pool_check.py after`, `three_once.py` and the audits ran.
- Audit gate (`audit_gate.py`): `audit gate: ok` after the ping (0 host-session paths), after the probes (3), after the lanes (12), before publication (12) and at the end (12).
- `check.py` exit 0 before the fix commit; `finish_round.sh` ok (`check-dogfood: ok`, no facts-drift line); closing `judge_loop.py check .planning/judge --gate --skills ai-kit-gsd-curated-config` exit 0 before the fix (`bar met: grade B or better; lowest percent 84.0, loop 43 base 84.8; digest current`) and after it (same line, `digest stale`). REJUDGE.md rebuilt after the fix: no diff.
- Refutations: none. Fix work: referee-one D8-1 (high) checked true: `classify-skills` sends jev each unsorted skill's name and redacted description (`skill_classify.py` `role_item`, `classify`), Step 0's question named only the changelog labels and the effort advice, and the command has no `--offline`. Step 0 now names that payload; the Skill roles bullet runs `classify-skills` only after Step 0's yes and otherwise offers inventory's `unsorted` skills for sorting by hand; the reference's Network consent section says the same. Pin `test_consent_names_the_skill_sort_payload` in `tests/test_curated_config_flow_text.py`. `fix_tests.sh` 20/20, `make ruff`/`pyright`/`vulture`/`pylint` pass, commit hook 40/40; the hook's deferred `tests.test_ai_kit_gsd_curated_config_matrix` passed at `37e5be4` under the orch guard (35 tests, 163.5 s, not killed).
- SKILL.md: 480 lines and 5361 body words before, 480 lines and 5418 after (the Step 0 paragraph rewrapped to stay at 480; the cap is 485).
- Gates on `37e5be4`: `make check-dogfood`, `ruff`, `pyright`, `vulture`, `pylint` exit 0; unit+arch under orch-guard exit 0 (219/219, peak 7, not killed).

## Stale-digest notes

- Stale before the loop: ai-kit-commit-fold, ai-kit-cross-ai, ai-kit-gsd-curated-config, ai-kit-gsd-spec-discuss, ai-kit-session-wake, ai-kit-spec-config, ai-kit-spec-execute-superpowers, ai-kit-spec-goal-prompt, ai-kit-spec-review, ai-kit-spec-review-checklist, ai-kit-spec-review-fixer, ai-kit-usage-metrics, jev-fast-decision.
- Stale by design after the round-1 no-rejudge fix (`intentional-stale.txt`): ai-kit-gsd-curated-config (`37e5be4`).
- Facts drift for ai-kit-spec-review (check-dogfood before the loop), found by a recorded run (`tmp/judge-44/drift_check.py`, a report rendered from a copy of `.planning/judge`): its module map gained `tests/test_curated_config_defaults.py`, `tests/test_curated_config_effort_jev.py` and `tests/test_curated_config_recommend.py`, which put `skills/ai-kit-spec-review` on `sys.path` since this phase's plans 44-02 and 44-03 (test count 173 to 176); the same render moved curated-config's eval count 9 to 12 and added the two new modules. Refreshed with `report.sh` in its own commit `a2b1dd6` (no round, no SKILL.md change); no facts-drift line since.

## Mtime check of the listed paths

`real_config_audit.py compare` (eleven labels, snapshot before the ping): `mtime check of the listed paths: unchanged` at every checkpoint. `audit_real_config.py tmp/judge-44/audit.marker`: flagged=0 after the ping, 3 after the probes, 12 from the lanes to the end, all host-session writes: host Claude Code (`~/.claude/skills/synced`) and the codex app-server daemon (`~/.codex` logs database, models cache, daemon updater log, packages, tmp/arg0-linux). Nothing under `~/.config/opencode`, `~/.pi` or `~/.gsd`. Runner state: 0 files after the ping and at the end.

## Deviations

- Waits used `lanes.py wait --max-seconds 140` repeated in the foreground (at most 150 s per call, orchestrator rule) instead of the plan's single 900 s and 4200 s waits; the probes ended within the first poll and the lanes within the fifth.
- HEAD moved from the reviewed `787463a` to `a2b1dd6` before round 1 by the facts refresh, which touched only the two generated judge reports.
- Medium findings not taken (no further round): body size and a routing table, the Step 3 checklist, near-miss trigger queries, router-only and jev-precondition eval fixtures, a standalone `ensure-runner` over an existing `.new`, the full-permissions disclosure at the Step 3 question, offline use of a supplied inventory, and source dates for the gsd-core 1.22.0, Codex, opencode, pi and `gsd-config` mode claims.

## Round 2

Why: the skill changed after the round-1 fix (`aa84604`, `fix(44): a general request never overrides an owner's false`, from the closing-gate evals: one NEVER line in SKILL.md, one sentence in `references/writes.md`, pins in `tests/test_curated_config_flow_text.py`), so the loop-back rule sent it back to this loop as round 2 of 3. Probes, pool and count were kept from round 1.

- HEAD `aa84604` pinned in `head.txt`; `judged.py`: `changed: ai-kit-gsd-curated-config`; no facts drift (recorded `drift_check.py` run); `intentional-stale.txt` emptied; `legacy retry: none`.
- Ping (`ping_round.py 2`): `ping judge-referee-one: ok`, `ping judge-referee-three: ok`, exit 0; runner state 0 files; audit gate ok (0 host-session paths); launch gate `pool: launch`, `three: lane`. `next_round.sh` ok (no snapshot: it was taken before the ping; pool before ok, pool identity ok, evals gate ok, `tests.test_skill_evals_shape` ok).
- Lanes: both ok on the first attempt (`seat_state.py` both `done`); no relaunch, no substitute; `three_once.py` exit 0. Frozen tree: HEAD equalled `head.txt` and the porcelain was empty through `check.py`, `pool_check.py after` and the audits; audit gate ok after the lanes and before publication (12 host-session paths, mtime unchanged).
- Scores (percent, grade, critical/high): referee-one B 84.0 (0/3), referee-three B 86.4 (0/0). Gate line: `worst 84.0 B; critical 0; high 3; bar met: grade B or better; lowest percent 84.0, loop 43 base 84.8`; `regression.py`: delta -0.8, regression no. `finish_round.sh` ok; closing `check --gate` exit 0. `decide.py met 3 2`: `fix`, so no further round.
- Refutations: none. Each high was checked true: D6-1, the Step 3 execution yes/no did not say a yes runs every exec target with full permissions; D8-1, a Step 0 decline left `inventory` (no `--offline`; catalog services, cache writes, the jev TCP check) running; D8-2, the repeated dry run predicts a new config's removals from the same inventory snapshot, while `apply` reconciles from the config `config-new-project` actually created and does not compare the two (`apply.py` `_predicted_reconcile`, `_prepare_writes`).
- Fix `f8dce83` with `verdicts/44/ai-kit-gsd-curated-config/r2/fixes.md`: the Step 3 question names the full-permissions effect and Step 4 repeats it (detail and the `.new` case in `references/writes.md` Cross-AI execution); the Step 0 question names what `inventory` reaches and a no skips it, Step 1 does not run it after a Step 0 no (detail and the not-asked notice in `references/docs-and-cascade.md` Network consent); Step 4 says the second dry run cannot confirm predicted removals and points to the new `references/writes.md` section "Removals on a new config" (compare the apply report's `reconciled` keys with the approved rows after apply). Pins `test_consent_covers_the_inventory_reads` and `test_exec_question_and_new_config_removals`. `fix_tests.sh` 20/20; `make ruff`/`pyright`/`vulture`/`pylint` pass; commit hook 40/40 (matrix deferred to push). REJUDGE.md rebuilt after the fix: no diff; closing `check --gate` exit 0 with `digest stale` (by design).
- SKILL.md: 482 lines and 5449 body words before, 484 lines and 5499 after (cap 485); the procedure detail went to the two references.
- Missed A again: `p44-10 missed A: ai-kit-gsd-curated-config B 84.0` (round 2).
- Medium findings not taken (no further round): body size, the Step 0 and Step 3 sub-checklists, a runner-only route in Scope, near-miss trigger queries, router-only eval fixture, and source dates for the pi, opencode, `gsd-config` mode, Codex and plan-checker line claims.

## Round 3

Why: the skill changed after the round-2 fix (`b9ad6be`, `fix(44): the cascade always confirms the detected base branch`, from the second closing-gate evals: Step 2's Base branch item reworded, pinned in `tests/test_curated_config_flow_text.py`), so the loop-back rule sent it back as round 3, the last round of the cap. Probes, pool and count were kept from round 1.

- HEAD `b9ad6be` pinned in `head.txt`; `judged.py`: `changed: ai-kit-gsd-curated-config`; no facts drift (recorded `drift_check.py` run); `intentional-stale.txt` emptied; `legacy retry: none`.
- Ping (`ping_round.py 3`): `ping judge-referee-one: ok`, `ping judge-referee-three: ok`, exit 0; runner state 0 files; audit gate ok (0 host-session paths); launch gate `pool: launch`, `three: lane`. `next_round.sh` ok.
- Lanes: both ok on the first attempt (`seat_state.py` both `done`); no relaunch, no substitute; `three_once.py` exit 0. Frozen tree held through validation; audit gate ok after the lanes and before publication (6 host-session paths, mtime unchanged).
- Scores (percent, grade, critical/high): referee-one B 84.8 (0/2), referee-three B 84.0 (0/0). Gate line: `worst 84.8 B; critical 0; high 2; bar met: grade B or better; lowest percent 84.0, loop 43 base 84.8`; `regression.py`: delta -0.8, regression no. Closing `check --gate` exit 0. `decide.py met 2 3`: `fix`.
- Refutations: none. D8-2: checking a new config's predicted removals after apply only reports them after the write (`apply.py` creates the config and reconciles in the same run). D8-3: the reference's "https only, with a 15-second timeout" overstated the fetch (`gsd_docs.py`: https checked on the starting URL only, redirects followed; the timeout is per socket operation).
- Fix `8c8959e` with `verdicts/44/ai-kit-gsd-curated-config/r3/fixes.md`: Step 4 reworded within its line (no dry run confirms the predicted removals; offer to create the config first); `references/writes.md` "Removals on a new config" runs `ensure-project` as its own approved write, then inventory, recommend, the replayed edits and a dry run whose `remove` rows are read from the created config, with the after-apply comparison only for a user who declines; the fetch sentence in `references/docs-and-cascade.md` now states the coded limits. Pins updated and added in `tests/test_curated_config_flow_text.py`. `fix_tests.sh` 19/19; the four lints pass; commit hook 40/40. REJUDGE.md rebuilt after the fix: no diff; closing exit 0 with `digest stale` (by design).
- SKILL.md: 484 lines and 5507 body words before and after (cap 485).
- Outcome: bar met, then fixed under the no-rejudge rule; the loop is closed at the three-round cap. Missed A: `p44-10 missed A: ai-kit-gsd-curated-config B 84.0` (round 3).
- Medium findings not taken (cap reached): body size and a subcommand reference move, a runner-only route in Scope, the description's internals, near-miss trigger queries, eval fixtures (jev precondition, v1 overrides, the declined-reads case), an offline fork for a supplied inventory, and source dates for the pi, Codex, opencode, `gsd-config` and gsd-core claims.
