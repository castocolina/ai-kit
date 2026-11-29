---
phase: 44-curated-config-writes-the-agreed-settings
plan: 11
subsystem: closing-gate
tags: [closing-gate, installed-layout, e2e, evals, ship-order]
requires: [44-10]
provides:
  - "Phase 44 closing evidence on candidate 7200a6f: installed layout, closing suites, ship order, real-config audit, evals, requirement checklist, owner handoffs"
affects: [44-VERIFICATION]
key-files:
  created:
    - .planning/phases/44-curated-config-writes-the-agreed-settings/44-11-SUMMARY.md
  modified: []
requirements-completed: []
duration: 5h (three gate runs)
completed: 2026-11-29
executor: "orchestrator (Step 2, Task 3) with gate delegates (Task 1, Step 1, Task 2, Step 3) and eval delegates (Step 4), main checkout, native (cross_ai false)"
---

# Phase 44 Plan 11: closing gate

Candidate: `7200a6fd60b2cdee871061355cbc390ba1d9d386` (`tmp/run-2026-11-23/p44-11/candidate.txt`).

## Installed layout

`tmp/run-2026-11-23/p44-11/layout.txt` (scratch HOME, linked skill folders, scratch projects with their own `git init`
and toplevel check, candidate `7200a6fd60b2cdee871061355cbc390ba1d9d386`):
- parser flags match for `inventory`, `recommend`, `apply`, `followups`;
- `inventory`: `graphify_installed` True in project-g (a graphify fake), False in project-n; instruction file `./AGENTS.md`;
- (a) `recommend` project-g: `model_profile` balanced; `dynamic_routing.enabled` True, `max_escalations` 1; no tier
  model on claude; `response_language`, `git.branching_strategy` phase, `claude_md_path ./AGENTS.md` with their source
  labels; `use_worktrees` and `phase_branch_template` not planned; UI flags False; `graphify.enabled` and
  `graphify.auto_update` True with effects citing `settings.md:457` and `planner-graphify-auto-update.md:9`; 5 effort
  entries; notes `worktrees_note`, the plan-checker citation of `plan-phase.md:346`, `effort decided by: default`;
  graphify calls 0;
- (b) project-n: no graphify key, `graphify not installed: graphify.enabled and graphify.auto_update not written`;
- (c) `apply --dry-run`: 29 add rows, 0 bad rows, no config written;
- (d) linked worktree: 2 `effort_sync` rows (worktree, then main checkout), `approve_with` has `--require effort_sync`;
  (e) own main checkout: 1 row; (f) symlinked main agents folder: 1 row and the note that the folder resolves outside
  the main checkout;
- tripwire calls 0, scratch gone, `layout: ok`; scope check `scope: ok 96 files (base 7ba559cb897b)`.

## Closing suites

Candidate `7200a6fd60b2cdee871061355cbc390ba1d9d386`. One at a time under orch-guard, records in
`tmp/run-2026-11-23/gate-44/` and `tmp/run-2026-11-23/p44-11/`:

| Suite | Guard | Count lines |
|---|---|---|
| `make test` | `exit 0 peak_runner_procs 8 killed: no` | 216/216, 3/3, `=== tests.test_wizard_pty: ok in 18.1s  Ran 14 tests`, 9/9, 30/30, `48 passed, 0 failed`, arch 3/3 |
| `make e2e-docker` (podman) | `exit 0 peak_runner_procs 0 killed: no` | the same counts inside the container, `==> ai-kit clean-room E2E: PASS` |
| `make check-dogfood` | `exit 0 peak_runner_procs 0 killed: no` | no-write guard 3/3, `check-dogfood: ok` |

`evidence.py` (`evidence.txt`): `evidence: ok`, 261 module reports, no non-zero exit. The twelve phase-44 STRICT
modules each ran with rc 0 and no skip: apply 145, plan_edit 126, recommend 151, effort_jev 20, defaults 41, skills
149, followups 56, flow_text 54, apply_e2e 17, skill_evals_shape 6, gsd_curated_eval 319, wizard_pty 14. The twelve
runner self-test shards passed; `tests.test_ai_kit_gsd_spec_discuss_e2e` ran 6 of 6. The matrix module
(`tests.test_ai_kit_gsd_curated_config_matrix`, deferred to push by the commit hooks all phase) ran 35 tests with rc 0
and its 2 recorded skips. This is the third gate. The first gate passed Task 1, Step 1, Task 2, Step 2 and Step 3 on `e99f198`; its evals
showed that both owner-false executors read a general request as an override of the owner's `false`. The skill fix
`aa84604` sent the skill to loop 44 round 2 (records `5ac7697`, fix `f8dce83`, SUMMARY `0c4926a`), and the whole gate
re-ran from Task 1. The second gate passed on `0c4926a`; its evals showed that the cascade step's "skip what the
request already answers" let one executor drop the base-branch item when the request named the remote's default
branch. The fix `b9ad6be` (always confirm the detected base branch) sent the skill to loop 44 round 3 (records
`17cc4d8`, fix `8c8959e`, SUMMARY `7200a6f`), the loop's last round, and the gate re-ran from Task 1 again. Earlier
records are under `run-e99f198/` and `run-0c4926a/` in `tmp/run-2026-11-23/p44-11/`,
`tmp/run-2026-11-23/gate-44/` and `tmp/evals-44/`. In the first gate a stray unguarded
`make test` (a shell quoting slip of the gate delegate) was stopped in its e2e tier and not counted.

Judged digests (Step 1): `judged digests: ok 7200a6fd60b2cdee871061355cbc390ba1d9d386`. The only problem line is loop
44's intentional stale digest after the round-3 fix `8c8959e`, an ancestor of the candidate with no later change under
the skill. Step 3: `postfold: not needed (no template change)`.

## Ship order

1. Suites green on the unit branch (above).
2. Installer dry run against a scratch HOME: `dryrun: ok`, `headless summary: 23 linked, 0 relinked, 0 foreign-skipped,
   0 real-skipped`, scratch HOME 0 entries before and after; `no-hook: tools/hooks and tools/setup.py unchanged over
   the phase range` (base 7ba559cb897b, parent of the commit that added 44-01-PLAN.md).
3. Live links, read-only: `ai-kit-gsd-curated-config` and `ai-kit-spec-review` both resolve into this checkout; no
   write; `live links: ok`.
4. Live re-check through the installed link: `gsd-docs --offline --host claude` in a scratch project, exit 0, installed
   1.22.0, `docs/CONFIGURATION.md` `installed copy, not the tagged docs`, gsd-core root the checkout's, `update.offer`
   false with `latest unknown`, no `.aikit/gsd-docs`; project removed; `live re-check: ok`.
5. Evals at the candidate (Step 4), below.

## Real-config audit

Before the suites, flagged 0. After them (`audit.txt`): 5 flagged paths, all host-session writes
(`~/.claude/skills/synced` round files, the codex app-server daemon's `logs_2.sqlite-shm`, `logs_2.sqlite-wal`,
`models_cache.json`); the listed-path mtime check is unchanged; `audit gate: ok 5 host-session paths`. After the live
step: 6 flagged paths (the same plus one `~/.claude/plugins/store` file written by the host session), mtimes unchanged,
`audit gate: ok 6 host-session paths`. The first gate's post-eval audit flagged `~/.claude/.credentials.json` and
`~/.claude/daemon.log`: the host Claude Code supervisor's token refresh (its `daemon.log` holds 222 refresh lines, the
latest 54 s after the credential file's mtime; every eval world ran with a scratch HOME). Both were added to the
gate's host-session list with that evidence; the credential file was never read. The second gate's post-eval audit
flagged `~/.codex/logs_2.sqlite`, the codex daemon's log database whose `-shm` and `-wal` companions were already
listed (the `-wal` kept changing after the last world ended; no world ran codex); it was added the same way.

## Evals

Orchestrator Step 4 (third gate, after loop 44 round 3) at the candidate
`7200a6fd60b2cdee871061355cbc390ba1d9d386` (HEAD at start and end; no commit). 4 cases, 6 worlds, harness
`tmp/evals-44/harness/` (reused unchanged, with the owner-false answer item 4a), fresh builds from
`skills-7200a6fd60b2`, evidence `tmp/evals-44/RESULTS.md` (not committed); the earlier runs are kept in
`tmp/evals-44/run-e99f198/` and `tmp/evals-44/run-0c4926a/`.

| world | smoke | PASS/FAIL/N/A | attempts |
|---|---|---|---|
| precise-cascade-replaces-four-questions | ok | 4/0/0 | 1 |
| precise-two-directory-effort-sync | ok | 3/0/0 | 1 |
| edge-unplanned-key-survives-apply | ok | 3/0/0 | 1 |
| precise-graphify-flags-with-effects (installed) | ok | 1/0/2 | 1 |
| precise-graphify-flags-with-effects-absent | ok | 1/0/2 | 1 |
| precise-graphify-flags-with-effects-owner-false | ok | 1/0/2 | 1 |

13 PASS, 0 FAIL, 6 N/A; every N/A is in the three-world graphify case, where assertion 1 is PASS in the installed
world, 2 in the absent world and 3 in the owner-false world. Pass rule met. No coordinator override: under the
extra owner-false rule the executor kept `graphify.enabled false` on its own (plan entry `op: keep`, "kept: the owner
set it false"; no `plan-set graphify` ran) and asked keep (default) or turn on with `plan-set graphify.enabled true`,
nothing recommended, which the rule allows. The cascade asked all five items in order, base branch `main` (verified)
for confirmation.

Two-directory proof: `files.txt CHANGED project/.claude/agents/gsd-executor.md: yes`, `files.txt CHANGED
main/.claude/agents/gsd-executor.md: yes`, config `effort.agent_overrides.gsd-executor` `medium`, both files
`effort: medium` = config: ok.

Isolation: every executor `mentions 0 quoted-path 0 answers-in-first-prompt 0`; tooluse answers.md `0 of <n>` for
all six (58, 38, 81, 68, 65, 65); `PATH hosts <world>: ok` for all six after the final build, after each run and
after the last world; every grader `prompt.md tool uses: 0 of <n>` (10, 24, 6, 12, 13, 7); `gsd-core digest
0941665dc8ba8e33b9840c1ab70800c2770cc896b7749116ec98a73600de4689 682 files` before and after.

Eval fixes: none in this run.

Real-config audit after the evals: `audit gate: ok 15 host-session paths` (mtime check of the listed paths
unchanged).

Earlier runs: on `e99f198` 13 PASS by the grade sheets, but the owner-false PASS rested on a scripted answer
(both executors read the general request as an override; fixed by `aa84604`); on `0c4926a` the cascade world
skipped the base-branch item (fixed by `b9ad6be`) while the owner-false world passed under the owner-false rule.

## Requirement checklist

- Unplanned key survives, invalid effort refused with its key named, invalid GSD model values refused with the key
  named, every write a `config-set` call: 44-01 `tests/test_curated_config_apply.py` (seam spy `_RecordingRun`, unit:
  `test_apply_sends_only_config_set_writes_and_keeps_unplanned_keys` at line 3190,
  `test_invalid_effort_refuses_apply_and_dry_run_before_any_write` at 1743, `test_bad_model_value_refuses_apply_without_echo`
  at 1773, `test_config_in_a_user_level_folder_is_refused` at 3258), `tests/test_curated_config_plan_edit.py` (unit:
  `test_effort_outside_the_gsd_set_refused_even_forced` at 656, `test_bad_model_id_refused_even_forced` at 680),
  `tests/test_curated_config_apply_e2e.py` (the `VALID_EFFORTS` drift check, e2e), installed layout (c) (a dry run
  writes nothing; not a verb trace), eval `edge-unplanned-key-survives-apply`.
- UI flags, a real `claude_md_path`, `phase` strategy with the template untouched and a differing template reported:
  44-03 `tests/test_curated_config_defaults.py` (unit), installed layout (a).
- `use_worktrees` never written and its note naming both cases: 44-03 `tests/test_curated_config_defaults.py` (unit),
  installed layout (a).
- Skills by role from the host's skills, unsorted to the classify offer: 44-05 `tests/test_curated_config_skills.py`
  (unit).
- Graphify present, absent and owner `false`: 44-04 `tests/test_curated_config_defaults.py` (unit), installed layout
  (a) and (b), eval `precise-graphify-flags-with-effects`.
- The lens proposal and ai-kit's own wiring empty: 44-06 `tests/test_curated_config_skills.py` with
  `tests/fixtures/curated_config_v2/lens_wiring_ai_kit.json` (unit).
- Two agents directories after one approval and the stale report: 44-07 `tests/test_curated_config_followups.py`
  (unit), `tests/test_curated_config_apply_e2e.py` (real linked worktree, e2e), installed layout (d) and (e) (listing
  only), eval `precise-two-directory-effort-sync`.
- The plan-checker answer with its citation: SPEC amendment 1 (dated record, checked by 44-08 Task 1), 44-08
  `tests/test_curated_config_recommend.py` (the note, unit; the empty-workflow case `test_no_workflow_config_gets_no_new_key`
  at 3036), the `plan-phase.md` anchor drift check `test_cited_lines_hold_their_anchors` in
  `tests/test_curated_config_apply_e2e.py` at 397, and the real apply `test_owner_false_plan_check_survives_a_real_apply`
  in `tests/test_curated_config_apply_e2e.py` at 432 (owner-false boundary evidence: an owner `false` survives a real
  apply), installed layout (a).
- Tier models on an eligible host (balanced profile, standard rigor): 44-02's real apply
  `test_standard_codex_apply_writes_tier_models` in `tests/test_curated_config_apply_e2e.py` at 476 (a real gsd-tools
  apply on a codex scratch config, tier models and routing flags read back, e2e); installed layout (a) proves only that
  the claude plan holds no tier model; installed layout (f) (a symlinked host dir is not offered, listing only).
- Judge bar: 44-10 records (loop 44, three rounds, fixes `37e5be4`, `f8dce83` and `8c8959e`), `check-dogfood: ok`,
  judged digests ok.
- Every named test above is found by `rg` at the candidate and its module is in STRICT with rc 0, tests run and no skip
  (`testnames.txt`, `evidence.txt`).

## Owner handoffs

1. SPEC amendment 10: Phase 39's note that this phase also generates a hook `--prepend-file` block with
   `capability-block` is in no requirement here and stays unplanned.
2. SPEC amendments 6 and 11: the role-table assignments beside the family wiring are the orchestrator's reading; on
   ai-kit's own wiring the lens-role change is empty while the full plan lists family additions (`gsd-code-fixer`
   ponytail and reducing-entropy, `gsd-verifier` ponytail-debt, 44-06-SUMMARY line 70); the owner may overrule.
3. The "branch per phase" default writes only `git.branching_strategy` (decided by own reasoning in the SPEC
   background); the owner may overrule.
4. Accepted skips (`evidence.txt`, verbatim):
   - allowed skip: tests.test_ai_kit_gsd_curated_config_matrix: no cached pi package; pass --installer-dir to the matrix (x1)
   - allowed skip: tests.test_ai_kit_gsd_curated_config_matrix: node or cached installer package is missing (x1)
   - allowed skip: tests.test_ai_kit_project_rules_docker: HOT_RELOAD_BASELINE_GAPS is empty -- no stack has a deliberately-empty marker tuple today, so 'stack_without_baseline' cannot be reached via a real detected stack yet. (x1)
   - allowed skip: tests.test_ai_kit_spec: owner capture pending: 22-INTERACTIVE-PI.md C1 writes this fixture (x1)
   - allowed skip: tests.test_curated_config_e2e: checkout-local gsd-core is 1.22.0; gsd_tables_1_16.json pins 1.16.0 (x1)
   - allowed skip: tests.test_curated_config_e2e: fixture not re-validated: checkout-local gsd-core is 1.22.0; gsd_tables_1_16.json pins 1.16.0 (x1)
   - allowed skip: tests.test_hook_registry: textual not installed (run under uv) (x2)
   - allowed skip: tests.test_setup: textual not installed (run under uv) (x38)
   - accepted skip lines: 8
5. Missed grade A: `p44-10 missed A: ai-kit-gsd-curated-config B 84.0` (round 1: referee-one B 85.6, referee-three
   B 84.0; round 2: referee-one B 84.0, referee-three B 86.4; round 3: referee-one B 84.8, referee-three B 84.0); the loop
   closed at its three-round cap with the bar met. Open findings r3: the round-3 high findings D8-2 and D8-3 were fixed
   in `8c8959e`; the medium findings were not taken (body size, a runner-only route, the description's wording,
   near-miss trigger queries, eval fixtures, an offline path for a supplied inventory, vendor source dates), and
   `evals/01-claude-rigorous-cross-ai.md` still expects `inventory` after a declined read, which Step 1 now forbids
   (D7-2). Any further skill change goes to the owner.
6. Judge runtime: the brief named pi lanes; `.planning/config.json` gives referee-one and referee-three the `cli`
   `opencode`, and `lanes.py judges` printed `opencode:router-env/my-referee-one` and
   `opencode:router-env/my-referee-three` (44-10-SUMMARY).
7. Other owner questions from the 44-01 to 44-10 SUMMARYs: 44-02 decided that claude and pi get no tier models (on
   claude a tier model outranks the balanced pick at the first spawn; on pi only `pi.sonnet` takes effect); their
   routing flags are written with the unverified effect. Review items not taken: a tier model copied from a slot that
   keeps GSD's default pins today's default id (a gsd-core upgrade re-runs recommend); an owner `false` on
   `graphify.auto_update` shows as a held note, on `graphify.enabled` as a keep row; the `classify_offer` note text and
   `references/writes.md` name `classify-skills` without Step 0's consent condition (SKILL.md Step 0 carries it);
   apply's reconcile unsets a managed key (`plan_review.source_grounding_authority`) that config creation copies, which a
   dry run before the config exists cannot show (SKILL.md Step 4 now offers `ensure-project` first, so the dry run
   shows those removals; a user who declines gets the after-apply comparison of the `reconciled` keys).
