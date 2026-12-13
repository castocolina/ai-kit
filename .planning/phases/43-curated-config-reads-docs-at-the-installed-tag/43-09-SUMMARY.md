---
phase: 43-curated-config-reads-docs-at-the-installed-tag
plan: 09
subsystem: judge
tags: [skill-judge, loop-43, jdg-04, referee-one, referee-three, ping-lanes]
requires: [43-08]
provides:
  - "Loop 43 records for ai-kit-gsd-curated-config (1 round); REJUDGE.md and facts.json regenerated"
  - "The curated-config skill meets the AGENTS.md bar with no regression (closing gate); round 1's 3 high findings fixed under the no-rejudge rule; grade A missed (B 84.0)"
affects: [43-10, 43-11]
key-files:
  created:
    - .planning/judge/loops/43.json
    - .planning/judge/verdicts/43/
  modified:
    - .planning/judge/REJUDGE.md
    - .planning/judge/facts.json
    - skills/ai-kit-gsd-curated-config/SKILL.md
    - skills/ai-kit-gsd-curated-config/references/docs-and-cascade.md
    - tests/test_curated_config_flow_text.py
requirements-completed: []
duration: 40min
completed: 2026-11-28
executor: "orchestrator delegate in the main checkout (cross_ai false); judge lanes opencode router-env/my-referee-one and router-env/my-referee-three (pool) through the project runner, review mode, --host none; no native substitute needed; fix edits and commits by the delegate"
---

# Phase 43 Plan 09: Loop 43 skill-judge loop

Commits: records r1 `f9347fe`; fix r1 `c8894f2`.

## Judged set

`tmp/judge-43/judged.py` (`judged self-check: ok`, including the empty-set and unchanged-spec-config cases), base `530a03a^` (the parent of the commit that added 43-01-PLAN.md), at HEAD `a5fe273`: `changed: ai-kit-gsd-curated-config`. `judged-decisions.txt`: `ai-kit-gsd-curated-config judged: SKILL.md changed`. `ai-kit-spec-config`'s SKILL.md was not changed by this phase, so the central-skill grade-A target does not apply to this loop. Fact-only: none. No roster edit. Drivers copied from `tmp/judge-42/` (49 names) by `copy_drivers.py` (zero `collision:` lines, `pool sites: ok`); `fix_tests.sh` and `closing.sh` rewritten for this skill; `compile: ok`; `gate self-test: ok`. The loop waited for the phase code review and ponytail review (fix chunks `215dd73..f956de9`, `b6d61ae..c2402ae`, SPEC amendments `afdc98b`, `a5fe273`); `p43-09 reviewed: a5fe273...` and the judges line are in `tmp/judge-43/ledger.md`, and the round was staged and pinned at that HEAD.

## Loop 43 bar results

| Skill | Round | Worst percent | Grade | Bar | Prior base | Regression line | Findings (crit+imp+high) | decide.py row | Outcome | Fix commit |
|---|---|---|---|---|---|---|---|---|---|---|
| ai-kit-gsd-curated-config | 1 | 84.0 (referee-one) | B | met: grade B or better | 81.6 (loop 39 r1) | +2.4, no regression (gate and `regression.py` agree) | 3 (referee-one 3) | fix | bar met, then fixed under the no-rejudge rule | `c8894f2` |

Per round (percent, grade, critical/high): r1 referee-one B 84.0 (0/3), referee-three B 87.2 (0/0); 3 -> fix.

Count rule: `judge_loop.py count` gave 2 (no count-1 path).

Missed A: `p43-09 missed A: ai-kit-gsd-curated-config B 84.0` (both judges at B; target A not reached, the bar result stands).

## Loop 43 facts for the verifier

- The judges scored the skill text and its evals as transcript-assessed text, never executed runs. The behavioural evidence is `tests/test_curated_config_docs.py`, `tests/test_curated_config_changelog.py`, `tests/test_curated_config_gsd_docs_cli.py`, `tests/test_curated_config_plan_edit.py`, `tests/test_curated_config_cascade.py`, `tests/test_curated_config_flow_text.py` and `tests/test_curated_config_v1_records.py`, run by plan 43-11's `make test` (all passed in this plan's unit+arch run, 217/217).
- Referee ping before round 1 (`ai-kit-spec.py ping-lanes` through `ping_round.py 1`, keys `judge-referee-one`, `judge-referee-three`): `ping judge-referee-one: ok`, `ping judge-referee-three: ok`; launch gate `pool: launch`, `three: lane`. The first ping run exited 9 only because the audit marker had been written before the two-hour pause for the review chunks: the five runner-state files it listed were all older than the ping (latest 04:10:58; the ping ran 04:15:56 to 04:16:08). The marker was rewritten and the ping re-run once: exit 0, runner state 0 files, flagged=1 host-session path.
- Probes: both usable; pool 43 = referee-one + referee-three; `pool identity: ok`; `loop record: ok`; `pool check (before)/(after)`: ok; `evals gate: ok`; `tests.test_skill_evals_shape` ok; `legacy retry: none`; post-probe audit clean (mtime unchanged, HEAD equal to `head.txt`, porcelain empty).
- Lanes: referee-one ok on the first attempt. referee-three's first answer was refused at ingest (`attempt recorded without a verdict (D6 is below its max but has no finding)`, seen through a throwaway ingest); its one retry (`relaunch_one.py ... r1-retry-three`) was ok in 47 s. No substitute.
- Frozen tree: HEAD equalled `head.txt` (`a5fe273`) and no tracked file changed from the launch until `check.py`, `pool_check.py after`, `three_once.py` (exit 0, slot 1) and the audits ran.
- `check.py` exit 0 before the fix commit; `check-dogfood: ok` after the records commit and on the final tree; closing `judge_loop.py check .planning/judge --gate --skills ai-kit-gsd-curated-config` exit 0 with its `: loop 43` line (`bar met: grade B or better; lowest percent 84.0, loop 39 base 81.6; digest stale`). REJUDGE.md rebuilt after the fix: no diff.
- Fix work (each high checked against the cited text and code, none refuted): the reference reads doc text only from a present, readable `cache_path`; a null or unreadable one (a fetched row with `cache refused`) relays the note and falls back to the installed copy label or an unverified claim; the NEVER line keeps the update-offer and `gsd update` rule and names the one user-level write exception, an approved Step 6 `installer` row (a non-Claude `--local` install rewrites `~/.gsd/defaults.json`), with a stop under a no-user-writes request; the pi session steer names both pi agent shell tools (`bash`, `powershell`, from pi's installed environment-variables doc) and says `inventory` reads `PI_PROVIDER` alone. Three pins added in `tests/test_curated_config_flow_text.py`. `fix_tests.sh` 19/19, `make ruff`/`pyright`/`vulture`/`pylint` pass, commit hook 38/38; the hook's deferred `tests.test_ai_kit_gsd_curated_config_matrix` passed at `c8894f2` under the orch guard (35 tests, 150.4 s).
- SKILL.md: 461 lines and 5059 body words before, 461 lines and 5090 after (two paragraphs and the Step 5 heading rewrapped, no wording change, to stay at 461).
- Gates on `c8894f2`: `make check-dogfood`, `ruff`, `pyright`, `vulture`, `pylint` exit 0; unit+arch under orch-guard exit 0 (217/217, peak 6, not killed).

## Stale-digest notes

- Stale before the loop: ai-kit-commit-fold, ai-kit-cross-ai, ai-kit-gsd-curated-config, ai-kit-gsd-spec-discuss, ai-kit-session-wake, ai-kit-spec-config, ai-kit-spec-execute-superpowers, ai-kit-spec-goal-prompt, ai-kit-spec-review, ai-kit-spec-review-checklist, ai-kit-spec-review-fixer, ai-kit-usage-metrics, jev-fast-decision.
- Stale by design after the round-1 no-rejudge fix (`intentional-stale.txt`): ai-kit-gsd-curated-config (`c8894f2`). `stale_after.py` exits 1 only for `judged still stale: ['ai-kit-gsd-curated-config']` for that reason, as in loops 41 and 42.

## Mtime check of the listed paths

`real_config_audit.py compare`: `mtime check of the listed paths: unchanged` after the probes, after the lanes and at the end. `audit_real_config.py tmp/judge-43/audit.marker`: flagged=1 after the ping and the probes, 20 from the lanes to the end. All are host-session writes, listed, not chased: host Claude Code (`~/.claude` credentials, daemon, plugins store, ponytail state, skills/synced) and the codex daemon (`~/.codex` logs, models_cache, app-server-daemon, packages, tmp). Nothing under `~/.config/opencode`, `~/.pi` (beyond session noise) or `~/.gsd`. Runner state after the lanes: 2 files, neither from this loop: `jev-answers.jsonl` (this loop made no jev call; `count` ran with `--no-jev`) and a pi execute-role baseline recorded at another HEAD (`d312486`) while this loop ran only opencode review lanes.

## Deviations

- The audit marker of step 2 predated the pause for the review chunks, so the first round-1 ping run listed older runner-state files and exited 9; the marker was rewritten and the ping re-run once (see the facts above).
- The delegate's background monitor on the referee-three retry ended without waking it; the orchestrator flagged the finished retry, and the retry's driver-ingested verdict was then read with `lanes.py status`.
- Medium findings not taken (no further round): body size (move the runner exit-code catalog and the subcommand table to references), dry-run approval of runner artifact actions, the routers-only and v1-migration eval fixtures, near-miss trigger queries, source dates for the gsd-core 1.22.0, Codex and opencode flag claims, a Step 3 checklist, and a default for `--host` when exit 2 asks for it.

## Round 2

Why: the skill changed after the round-1 fix (`4d0a107`, three sentences in `references/docs-and-cascade.md` from the closing evals), so plan 43-11's judged-digest step sent it back to this loop. `tools/judge_loop.py` has no closed-loop state: a further round is the `r2` folder of loop 43 (rounds run r1..rN, cap 3), written by `prompt --round 2` and `ingest` through `next_round.sh`; probes, pool and count are kept from round 1.

- Ping at HEAD `4d0a107` (`ping_round.py 2`): `ping judge-referee-one: ok`, `ping judge-referee-three: ok`; audit flagged=0, runner state 0 files; gate `pool: launch`, `three: lane`. `next_round.sh` ok (pool identity ok, evals gate ok).
- Lanes: both ok on the first attempt; no relaunch, no substitute. Frozen tree: HEAD equalled `head.txt` through `check.py`, `pool_check.py after`, `three_once.py` (exit 0) and the audits (mtime unchanged; flagged=5 host-session paths under `~/.claude` and `~/.codex`; runner state 0 files).
- Scores (percent, grade, critical/high): referee-one B 84.8 (0/2), referee-three B 86.4 (0/0). Bar met: lowest 84.8 against the loop 39 base 81.6 (+3.2, no regression per the gate and `regression.py`); closing `check --gate` exit 0. `decide.py met 2 2`: `fix`, so no further round.
- Refutations: none. referee-one D8-1 (Step 0's question did not name the jev label call that an online run makes on a newer changelog, `cli.py` `_update_block` and `changelog.label_entries`) and D8-2 (the dry-run approval and the second comparison covered only config rows, while the dry run also reports `config_path` and runner `artifacts`, `apply.py` `script_preview`) were both checked true.
- Fix: the commit after this one, `fix(43-09): loop 43 round 2 judge findings in ai-kit-gsd-curated-config`, with its `fixes.md` in `verdicts/43/ai-kit-gsd-curated-config/r2/`. It also moves the runner exit-code catalog from SKILL.md to `references/runner.md` (`## Runner exits`, a medium finding of both judges in both rounds) to keep SKILL.md at 461 lines. SKILL.md 461 lines and 5090 body words before, 461 and 5092 after. The skill's digest is stale by design after that fix.
- Missed A again: `p43-09 missed A: ai-kit-gsd-curated-config B 84.8` (round 2).
