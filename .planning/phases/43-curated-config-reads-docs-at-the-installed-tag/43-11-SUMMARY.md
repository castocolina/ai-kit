---
phase: 43-curated-config-reads-docs-at-the-installed-tag
plan: 11
subsystem: closing-gate
tags: [closing-gate, installed-layout, e2e, evals, ship-order]
requires: [43-10]
provides:
  - "Phase 43 closing evidence on candidate a62088f: installed layout, closing suites, ship order, real-config audit, evals, requirement checklist, owner handoffs"
affects: [43-VERIFICATION]
key-files:
  created:
    - .planning/phases/43-curated-config-reads-docs-at-the-installed-tag/43-11-SUMMARY.md
  modified: []
requirements-completed: []
duration: 3h (two gate runs)
completed: 2026-11-28
executor: "orchestrator (Step 2, Task 3) with a gate delegate (Task 1, Step 1, Task 2, Step 3) and an eval delegate (Step 4), main checkout, native (cross_ai false)"
---

# Phase 43 Plan 11: closing gate

Candidate: `a62088f553dc70657dd1544a1f37cdfff628080b` (`tmp/run-2026-11-23/p43-11/candidate.txt`).

The first gate ran on 88185c0 and passed Task 1, Step 1, Task 2, Step 2 and Step 3. Its evals failed one assertion
(world b, assertion 3) on three gaps in `references/docs-and-cascade.md`. The fix `4d0a107` changed the skill after
its judge loop, so loop 43 ran round 2 (records `ed2a1e6`, fix `32b1d2f`, report facts `a62088f`). The whole gate
then re-ran from Task 1 on a62088f. The 88185c0 records are kept under `tmp/run-2026-11-23/p43-11/run-88185c0/`,
`tmp/run-2026-11-23/gate-43/run-88185c0/` and `tmp/evals-43/run-88185c0/`.

## Installed layout

`tmp/run-2026-11-23/p43-11/layout.txt` (scratch HOME, linked skill folders, scratch project with its own
`git init` and toplevel check):
- parser flags equal for `gsd-docs`, `cascade`, `recommend`, `plan-set`;
- (a) `gsd-docs --offline`: installed 1.22.0, sources `installed copy, not the tagged docs` / `unverified`, no
  update offer (`latest unknown`), no `.aikit/gsd-docs` written;
- (b) `cascade` claude only: `runtime.ask` false; (b2) claude and codex: `runtime.ask` true; (b3) copilot listed
  `not_selectable`;
- (c) `recommend` rigor standard, profile adaptive; (c2) `plan:rigor rigorous` and (c3) `plan:cross-ai.exec y`
  applied (op `header`);
- tripwire calls 0, `layout: ok`; scope check `scope: ok 77 files (base 6abcee37be00)`.

## Closing suites

One at a time under orch-guard, records in `tmp/run-2026-11-23/gate-43/`:

| Suite | Exit | Count lines |
|---|---|---|
| `make test` | 0 (peak runner procs 8, not killed) | 214/214, 3/3, `tests.test_wizard_pty` ok (14 tests), 9/9, 30/30, installer 48 passed 0 failed, arch 3/3 |
| `make e2e-docker` (podman) | 0 | same counts inside the container, lint passed, `clean-room E2E: PASS` |
| `make check-dogfood` | 0 | no-write guard 3/3, `check-dogfood: ok` |

`evidence.py`: `evidence: ok`, 259 module reports, none with a non-zero exit. The nine phase-43 modules
(`test_curated_config_docs`, `_changelog`, `_gsd_docs_cli`, `_plan_edit`, `_cascade`, `_flow_text`, `_v1_records`,
`_apply_e2e`, `test_wizard_pty`) each ran with rc 0 and no skip. Recorded skips are listed under Owner handoffs.

Judged digests (Step 1): `judged digests: ok a62088f…`. The only problem line is loop 43's intentional stale digest
after the round-2 fix `32b1d2f`, which is an ancestor of the candidate with no later change under the skill.
Step 3: `postfold: not needed (no template change)`.

## Ship order

1. Suites green on the unit branch (above).
2. Installer dry run against a scratch HOME: `dryrun: ok`, 23 links planned, scratch HOME 0 entries before and
   after, no hook or setup change in the phase range.
3. Live links, read-only: `ai-kit-gsd-curated-config` and `ai-kit-spec-review` both resolve into this checkout;
   nothing was written (`created-links.txt` empty).
4. Live re-check through the installed link: `gsd-docs --offline --host claude` in a scratch project, exit 0,
   installed 1.22.0, `docs/CONFIGURATION.md` `installed copy, not the tagged docs`, gsd-core root through the
   project's own link, `update.offer` false with `latest unknown`, no `.aikit/gsd-docs`; project removed;
   `live re-check: ok`.
5. Evals at the candidate (Step 4), below.

## Real-config audit

Before the suites, flagged 0. After them, 14 flagged paths, all host-session writes, and the listed-path mtime
check is unchanged (settings files, both skill links, `.gsd/defaults.json`). Seven of the 14 are `~/.codex`
app-server-daemon paths: the host's codex updater (pid 2236802, running since 2026-11-16) logged a scheduled
install check at 19:59:31.542, the same second as all seven mtimes. They were added to the gate's host-session list
with that evidence; `audit gate: ok 14 host-session paths`.

## Evals

`tmp/evals-43/RESULTS.md`, HEAD a62088f at start and end: 4 cases, 7 worlds (a, b, b2, b3, c1, c2, d), 24 PASS,
0 FAIL, 3 N/A. Each N/A is in a two-world case and its sibling world graded it PASS: b #4 by b2 and b3, c1 #4 by
c2, c2 #2 by c1. World b3 (declined, only `docs/CONFIGURATION.md` cached) was added for the clause "a changelog
fact with no cached file is unverified". World d adds an opencode host fake: with claude alone the plan offers no
cross-AI target, so the runner cannot render. On 88185c0 the result was 19/1/3 (world b #3); the text fix
`4d0a107` cleared it.

## Requirement checklist

- Tagged docs fetched and cached; the second run downloads no docs again (the registry latest check still runs
  online); offline label: 43-02 `tests/test_curated_config_docs.py` (unit, fake `fetch_fn`; cache confinement only
  from its linked-component tests), 43-04 `tests/test_curated_config_gsd_docs_cli.py` (CLI, fake fetch seam),
  installed layout (a) for the offline label, evals worlds b and b2 (fake network). No live read ran (owner handoff).
- Update offer with labels, none for docs-only or equal versions, pinned command: 43-03
  `tests/test_curated_config_changelog.py` (unit, fake jev and the no-jev default), 43-04
  `tests/test_curated_config_gsd_docs_cli.py`, evals worlds c1 and c2.
- No step runs `gsd update` or writes under `~/.claude`: 43-04's recorded-`run_fn` test, 43-07
  `tests/test_curated_config_flow_text.py` (doc contract), installed layout tripwire, real-config audit.
- Cascade order, none of the old four questions, runtime only with another host: 43-07 flow-text (doc contract),
  43-06 `tests/test_curated_config_cascade.py` (unit), installed layout (b) and (b2), eval world a.
- `rigorous`, cross-AI review and cross-AI execution reachable through `plan-set` (`plan:rigor`, `plan:profile`,
  `plan:cross-ai.review`, `plan:cross-ai.exec`) with derived defaults shown: 43-05
  `tests/test_curated_config_plan_edit.py` `TestHeaderEdits` and `tests/test_curated_config_recommend.py`,
  installed layout (c) to (c3), eval world d.
- Run record of eleven dated rows: 43-01 `43-V1-RUN.md` (recorded run) and `tests/test_curated_config_v1_records.py`.
- Decision record: 43-10 `tests/fixtures/curated_config_v2/v1_decisions.json` (owner's answers) and the guard.
- Judge bar: 43-09 records (loop 43, two rounds), `check-dogfood: ok`, judged digests ok.
- Evals of plan 43-08 and the reworded `precise-claude-rigorous-cross-ai`: executed at the candidate (Step 4).

## Owner handoffs

1. First live read: raw GitHub at the installed tag and the npm registry are read only in a skill run after the
   owner's network consent; the tests, the gate and the evals prove fake-fetcher behaviour only (plan 43-11).
2. Recorded skips (`evidence.py` `RECORDED_SKIPS`): `tests.test_curated_config_e2e` 2 skips (its fixture pins
   gsd-core 1.16.0, the checkout has 1.22.0); `tests.test_ai_kit_gsd_curated_config_matrix` 2 skips (no cached pi
   package; node or cached installer package missing).
3. Backlog from 43-10: 999.37 to 999.47, one merge entry per v1 subcommand.
4. Missed grade A (43-09): `p43-09 missed A: ai-kit-gsd-curated-config B 84.0` (round 1) and `B 84.8` (round 2);
   open findings r3: none (the loop closed at round 2, bar met).
5. Other open questions from 43-01 to 43-10: none. Eval grader notes left for follow-up: Step 0's consent question
   names the docs reads while Step 1's `inventory` may also reach the catalog services (disclosed at Step 1 since
   phase 17); SKILL.md Step 3 does not say what to do when cross-AI review is `y` but `recommend` proposes no
   review lane.
