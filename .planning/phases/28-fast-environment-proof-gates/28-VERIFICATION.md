---
phase: 28-fast-environment-proof-gates
verified: 2026-12-14T04:39:57Z
status: passed
score: 5/5 verified
covered_files:
  - ".planning/phases/28-fast-environment-proof-gates/28-01-PLAN.md"
  - ".planning/phases/28-fast-environment-proof-gates/28-01-SUMMARY.md"
  - ".planning/phases/28-fast-environment-proof-gates/28-02-PLAN.md"
  - ".planning/phases/28-fast-environment-proof-gates/28-02-SUMMARY.md"
  - ".planning/phases/28-fast-environment-proof-gates/28-03-PLAN.md"
  - ".planning/phases/28-fast-environment-proof-gates/28-03-SUMMARY.md"
  - ".planning/phases/28-fast-environment-proof-gates/28-04-PLAN.md"
  - ".planning/phases/28-fast-environment-proof-gates/28-04-SUMMARY.md"
  - ".planning/phases/28-fast-environment-proof-gates/28-05-PLAN.md"
  - ".planning/phases/28-fast-environment-proof-gates/28-05-SUMMARY.md"
  - ".planning/phases/28-fast-environment-proof-gates/28-06-PLAN.md"
  - ".planning/phases/28-fast-environment-proof-gates/28-06-SUMMARY.md"
  - ".planning/phases/28-fast-environment-proof-gates/28-07-PLAN.md"
  - ".planning/phases/28-fast-environment-proof-gates/28-07-SUMMARY.md"
  - ".planning/phases/28-fast-environment-proof-gates/28-08-PLAN.md"
  - ".planning/phases/28-fast-environment-proof-gates/28-08-SUMMARY.md"
  - ".planning/phases/28-fast-environment-proof-gates/28-09-PLAN.md"
  - ".planning/phases/28-fast-environment-proof-gates/28-09-SUMMARY.md"
  - ".pre-commit-config.yaml"
  - "Makefile"
  - "skills/ai-kit-spec-review/references/cross-ai-selftest.mjs"
  - "skills/ai-kit-spec-review/references/cross-ai.mjs"
  - "tests/cross_ai_selftest.py"
  - "tests/host_fakes.py"
  - "tests/test_arch.py"
  - "tests/test_cross_ai_runner_e2e.py"
  - "tests/test_cross_ai_selftest_logic_1_e2e.py"
  - "tests/test_cross_ai_selftest_logic_2_e2e.py"
  - "tests/test_cross_ai_selftest_logic_3_e2e.py"
  - "tests/test_cross_ai_selftest_logic_4_e2e.py"
  - "tests/test_cross_ai_selftest_logic_5_e2e.py"
  - "tests/test_cross_ai_selftest_runtime_1_e2e.py"
  - "tests/test_cross_ai_selftest_runtime_2_e2e.py"
  - "tests/test_cross_ai_selftest_runtime_3_e2e.py"
  - "tests/test_cross_ai_selftest_runtime_4_e2e.py"
  - "tests/test_cross_ai_selftest_runtime_5_e2e.py"
  - "tests/test_cross_ai_selftest_runtime_6_e2e.py"
  - "tests/test_cross_ai_selftest_runtime_7_e2e.py"
  - "tests/test_gate_scope.py"
  - "tests/test_staged_commit_e2e.py"
  - "tests/test_staged_mapper.py"
  - "tests/test_time_prepush.py"
  - "tools/check_dogfood.py"
  - "tools/env_matrix.py"
  - "tools/run_unittest_parallel.py"
  - "tools/staged_mapper.py"
  - "tools/time_prepush.py"
covered_digest: "v4:sha256:fb9b879e35b738c9c1159b52675c9f42a859b73c8688901d3eb764a12f2d9b67"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 5/5
  gaps_closed:
    - "GATE-02's conditional test-hook subtotal is 54.5 s, below 60 s."
  gaps_remaining: []
  regressions: []
  tested_commit: "9ac9ee1"
  tested_tree: "4fd7d0936ec85524a2ab4ca1a27b1821428c8e36"
  verifier: "Independent GPT-6.2-sol approved carry-forward for 01/03/04/05 and 02 conditional on test-hook subtotal <=60 s; condition met."
  limitations:
    - "The current six-environment check covers eight modules only; the full 299-module matrix is historical."
    - "Push-worst is a diagnostic, not an actual push; focused delta ran during deferred-e2e only."
    - "Dogfood passed with separate stale judge-record and round-cap warnings."
---

# Phase 28: Fast, environment-proof gates Verification Report

**Phase Goal:** The owner can commit and push without waiting on slow tests or tests that pass or fail depending on the caller's environment.
**Evidence reconciled:** 2026-12-14 04:39:57 UTC; tested commit `9ac9ee1`, tree `4fd7d0936ec85524a2ab4ca1a27b1821428c8e36`.
**Status:** Passed, 5/5 by current and explicitly historical evidence. The independent GPT-6.2-sol verifier approved carry-forward for GATE-01/03/04/05 and conditioned GATE-02 on a measured test-hook subtotal of at most 60 s; the recorded 54.5 s meets that condition. The fingerprint is from `tmp/ex74/fp28.json`.

## Current evidence (2026-12-14 04:39 UTC)

- **GATE-01:** `tmp/ex74/commit.log` records the commit hook passing 278/278 modules in 97.2 s after `pyproject.toml` triggered the shared-machinery fallback; two over-budget e2e modules were deferred to push. `tmp/ex74/finaltest.log` and `tmp/ex74/podman.log` each record all 13 staged-commit cases executed.
- **GATE-02:** `tmp/ex74/timing.log` records core 41.5 s (257/257) and wizard 13.0 s (14/14), test-hook subtotal 54.5 s against 60 s. The no-range push-worst diagnostic is 172.7 s, including 89.4 s deferred-e2e (2/2); it is not an actual push. The focused delta ran concurrently during deferred-e2e only, not the measured test hooks.
- **GATE-03:** `tmp/ex74/finaltest.log` and `tmp/ex74/podman.log` record host and clean-room Podman runs, each 302/302 modules, 57 installer checks and passing lint. Podman records the markdown-to-PDF e2e module as passing with zero tests run. The independent verifier confirmed all 5,336 tracked archive contents match. The historical `ac88c20` full matrix covers 299 modules in six environments; `tmp/ex74/delta.py` and `tmp/ex74/delta.log` instead run a limited direct parallel check of eight modules, identical in six environments. Despite the make labels, this is not a full current matrix.
- **GATE-04:** Host and Podman logs each record all 12 self-test shards and 28 runner cases passing. Historical stress evidence remains a bounded observation.
- **GATE-05:** Both logs record architecture 3/3 modules, including 131 `tests.test_arch` tests. Only covered file changed since `4c6a67b` is `tests/test_arch.py`, with skill-path renames. `tmp/ex74/dogfood.log` separately records dogfood passing with all three no-write guards executed, alongside stale judge-record and round-cap warnings.

## Earlier evidence reconciliation (historical: 2026-12-14 03:59 UTC)

The following refers to commit `4c6a67b`, tree `41c4dc7f36a976201d3e059eaeea61e8204d4dc4`; its current-tree descriptions and counts are historical.

- **GATE-01:** `tmp/scope71/commit73.log` records the staged hook's shared-machinery fallback passing 284/284 modules, with two over-budget modules deferred to push. `tmp/scope71/test73.log` records 13 staged-commit tests executed.
- **GATE-02:** `tmp/scope71/timing73.log` measures the test hooks only, back-to-back in hook order via `tools/time_prepush.py` `_timed` and verdict: 24 CPUs, 40% allocation, starting load 2.15; core 257/257 in 41.596 s and wizard 14/14 in 13.071 s, subtotal 54.667 s, under 60 s. This is not a whole-push timing.
- **GATE-03:** The historical `ac88c20` full matrix covers 299 modules in six environments. `tmp/scope71/delta73.log` adds a **limited** fresh check of `tests.test_project_rules_concurrency`, `tests.test_superpowers_reentry` and `tests.test_superpowers_review_reentry`: identical in all six environments using `env_matrix` setups and report checks with the direct parallel module runner and expected set limited to these three. Despite the make labels in the log, this is not a full current matrix. `tmp/scope71/podman73.log` records current clean-room Podman results for all 302 modules, 57 installer checks and lint.
- **GATE-04:** `tmp/scope71/test73.log` records all 12 self-test shards and runner tests passing. Runner and shards are unchanged since the historical stress run; that run remains a bounded observation, not a guarantee at every load.
- **GATE-05:** `tmp/scope71/recheck73.log` records architecture 3/3 passing after correction of a synthetic hardcoded model label.

Only covered changes since `0cc1716` are two new test module names in the generated Makefile and pre-commit listings; the actual core hook also includes those names.

## Earlier evidence reconciliation (historical: 2026-12-14 01:41 UTC)

The following refers to tree `7b33da64833f34839243a4904e0c5719d9bf5864` (`0cc1716^{tree}`); its current-tree descriptions and counts are historical.

The current plain `make test` run in `tmp/suc55/finaltest.log` records the matching tree and 300 passing modules (252 + 3 + 11 + 31 + 3), 57 installer checks, and 13 executed staged-commit cases. `tmp/suc55/smoke59.log` records the same tree, passing lint and dogfood, with all three no-write guards executed. Dogfood also reported judge-record warnings.

## Earlier current evidence and limits (historical)

- **GATE-01 — staged commit gate:** `tmp/suc55/envmatrix.log` records 13 executed staged-commit end-to-end tests in each environment at `ac88c20`. The matrix also records 57 installer checks passing per environment. The current plain run also executed all 13 staged-commit cases and passed all 57 installer checks.
- **GATE-02 — push timing and isolation:** `tmp/suc55/timing.log` records `c3b376f`: test hooks 68.7 s against a 60 s target, verdict fail; `tmp/suc55/timing3.log` records `daa5848`: 57.2 s, verdict pass. The runs had different starting loads (0.92 and 6.47) and both precede the Pi oracle and extra project tests; neither is a timing of the integrated tree. The no-range worst-case whole-push measurements were 264.4 s and 173.6 s respectively, not the test-hook subtotal. `tmp/suc55/validate28.log` records the listed validation hooks passing at `ac88c20`, with judge-record warnings; it is not current-tree validation.
- **GATE-03 — environment proof:** `tmp/suc55/envmatrix.log` records `make test` at `ac88c20` as identical across plain, host-session, no-host-cli, long-path, custom-TMPDIR and outside-git environments: 299 modules per environment, make exit 0. `tmp/suc55/container.log` records a clean-room container `make test` and `make lint` pass at `ac88c20`. These runs do not establish six-environment results for the newer inventory.
- **GATE-04 — load:** `tmp/suc55/loadproof.log` records a self-test passing with an injected factor of 2.5 at `daa5848`. `tmp/suc55/stress.log` records 12/12 self-test shards passing at `ac88c20` under 12 low-priority CPU stress workers with six-core affinity; `tmp/suc55/load-workers.log` records those workers stopping successfully. This is a bounded stress observation, not proof for every load level.
- **GATE-05 — planning isolation:** The `ac88c20` matrix and clean-room runs include the architecture suite; the earlier report below identifies the planning-read structural checks. These results are historical; the current plain run also passed the architecture suite.

Comparison of the candidate files with the prior checkout's `ac88c20` versions shows that `Makefile` changes only its generated inventory comment to add `tests.test_project_rules_concurrency`. `.pre-commit-config.yaml` adds the same module both to its generated inventory comment **and to the actual `unittest` pre-push entry**; the hook's runner command and Makefile recipes otherwise remain unchanged in these two-file comparisons; this comparison does not establish whether the runner source changed. The new inventory was not covered by the six recorded runs; it is included in the current 300-module plain run. Neither six-environment equivalence nor the historical timing is claimed for the new inventory.

## Historical verification (2026-11-07)

The following was the previous verifier's report at `7077c12`; its statuses, counts and line references are historical.

## Observable Truths (ROADMAP success criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Commit runs only covering modules in parallel, refused on failure (GATE-01) | VERIFIED | `staged-tests` hook at `.pre-commit-config.yaml:58` (`python3 tools/run_unittest_parallel.py --staged`). `uv run python -m unittest tests.test_staged_commit_e2e`: 13 tests OK (real staged commits in a temp repo, incl. refusal). `python3 tools/staged_mapper.py --stats`: 69 units, median 4 covering modules, max 59. `tests.test_staged_mapper` (71 tests) and `tests.test_gate_scope` (57) pass. |
| 2 | Pre-push full unit/arch/wizard suites well under 2.5 min; before/after recorded; no real host binary (GATE-02) | VERIFIED | `tools/time_prepush.py` present with `tests.test_time_prepush` (32 tests) passing; AGENTS.md "Push timing" records 183.9 s before and 30.7 s after for the two test hooks. Real push measured by the owner in 28-UAT.md (all pre-push hooks, exit 0 in 77 s; test hooks 55.6 s at that time). Host-CLI tripwire and structural test present. |
| 3 | Same result in plain terminal, host session, no host CLI, long path, custom TMPDIR, outside git; structural test for host CLI (GATE-03) | VERIFIED | `make test-env-matrix` target at `Makefile:116`; `tools/env_matrix.py` covered by `tests.test_env_matrix`. Recorded 28-08 result: `matrix: identical in 6 environments`; the path-length test fix is in 28-03. 28-UAT.md test 2: `make test` inside a real pi session, EXIT=0, same as a plain terminal, no real host binary call. `tests/test_arch.py:2164` `test_no_test_calls_a_host_cli` plus non-vacuity cases pass (103 tests OK). The 6-env matrix was not re-run (about 45 min). |
| 4 | Runner self-test passes under load; budgets scale with load; real limits unchanged (GATE-04) | VERIFIED | `loadFactor()` at `cross-ai.mjs:5245`; `selfTestLoadFactor = loadFactor(measuredLoadPerCpu())` at `:5536` scales only self-test ceilings; the in-file self-test checks the factor table (`:8489`). `tests.test_cross_ai_runner_e2e`: 28 tests OK in 16.3 s. |
| 5 | Structural test fails when a test reads `.planning/`; test data under `tests/` (GATE-05) | VERIFIED | `tests/test_arch.py:2143` `test_no_test_reads_planning` and `:2161` `test_planning_reader_exceptions_stay_empty` (empty exceptions); data under `tests/fixtures/archived`. `tests.test_arch tests.test_gate_scope tests.test_staged_mapper tests.test_time_prepush`: 4/4 modules OK. |

**Score:** 5/5 truths verified.

## Requirements Coverage

| Requirement | Status | Evidence |
|-------------|--------|----------|
| GATE-01 | SATISFIED | staged hook, mapper, 13-test temp-repo e2e; `deferred-e2e` hook at `.pre-commit-config.yaml:99` |
| GATE-02 | SATISFIED | time_prepush and its tests; recorded before/after in AGENTS.md; real push in 28-UAT.md |
| GATE-03 | SATISFIED | 6-env matrix identical (28-08), `make test-env-matrix`, host-CLI structural rule, real pi session run (28-UAT.md) |
| GATE-04 | SATISFIED | `loadFactor` clamp; real limits unscaled; runner e2e passes |
| GATE-05 | SATISFIED | structural `.planning/` rule, empty exception list, passing |

No orphaned requirement IDs: REQUIREMENTS.md maps exactly GATE-01..05 to Phase 28.

## Notes

- Covered files moved after the earlier report because later phases extended the unit list, hook entries and arch rules (`.pre-commit-config.yaml`, `Makefile`, `tests/test_arch.py`, `tests/test_gate_scope.py`, `tools/run_unittest_parallel.py`, `tools/staged_mapper.py`). The current tests pin the gate shape and pass, so the phase behaviour still holds.
- Running `tests.test_staged_commit_e2e` under system python skips all 13 (pre_commit not importable); under `uv run` they run and pass.
- The full `make test`, `time_prepush.py` timing and the 6-environment matrix were not re-run in this pass (parallel runs collide; matrix is about 45 min). Their last recorded results stand in 28-08 and 28-UAT.md.

## Human Verification

Historical UAT (28-UAT.md, 2/2): the agent acted on the owner's delegation on 2026-11-04. The compacted phase commits ran the staged hook, a failing staged test was refused in 28-06, and a real push to GitHub ran every pre-push hook with exit 0 in 77 s; the two test hooks measured 55.6 s. A separate `make test` ran in a real pi session in a herdr pane at phase tree `268e0ad`, with exit 0 and the same result as a plain terminal; the tripwire recorded no real host binary call. These are not new human checks on the integrated tree.

## Gaps Summary

The historical verifier reported no gaps. The 04:39 UTC re-verification carries forward all five must-haves using current and historical evidence; the current six-environment check is limited to eight modules, and the push-worst diagnostic is not an actual push.

---

_Historical verification: 2026-11-07, Claude (gsd-verifier). Evidence reconciliation: 2026-12-14._
