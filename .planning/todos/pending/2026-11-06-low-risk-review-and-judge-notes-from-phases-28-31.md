---
created: 2026-11-06T20:30:00.000Z
title: Low-risk review and judge notes left open by phases 28-31
area: tooling
severity: minor
files:
  - .planning/phases/28-fast-environment-proof-gates/28-REVIEW-FIX.md
  - .planning/phases/29-logical-commit-folding-and-the-shared-jev-ladder/29-REVIEW-FIX.md
  - .planning/phases/29-logical-commit-folding-and-the-shared-jev-ladder/29-JUDGE.md
  - .planning/phases/29.1-stacked-phase-branches-chained-prs-and-the-merge-chain-inserted/29.1-REVIEW-FIX.md
  - .planning/phases/29.1-stacked-phase-branches-chained-prs-and-the-merge-chain-inserted/29.1-JUDGE.md
  - .planning/phases/30-phase-boundary-index-refresh-code-exploration-rules-and-lens/30-REVIEW-FIX.md
  - .planning/phases/30-phase-boundary-index-refresh-code-exploration-rules-and-lens/30-JUDGE.md
  - .planning/phases/30.1-setup-wizard-component-cards-and-host-status-line-panes-inse/30.1-REVIEW-FIX.md
  - .planning/phases/30.2-cursor-status-line-parity-inserted/30.2-REVIEW-FIX.md
  - .planning/phases/31-removals-and-small-defects/31-REVIEW-FIX.md
---

## Problem

Quick task 261106-n8k (2026-11-06) went through every low/info review finding the phase 28-31 run
skipped, deferred or dismissed, and every open medium skill-judge finding. Owner rule (2026-11-06):
fix only a defect that could silently lose data or mislead with no agent noticing; record the rest
here. Each item below is low risk because it fails closed, shows up in a report or a refusal, or is
wording an agent reading the file can resolve itself. Fix them when the owning skill or module is
next touched (skill text items: the Phase 32.x re-judge batches).

## Notes

Format: item (phase): why low risk; how an agent notices it.

### Code and tests

- 28 IN-01 `--pushed` trusts a covering set the mapper marked untrusted (28): owner decision, matches the documented behaviour; the push hook prints the covering set it ran.
- 28 IN-02 guard result regex fails closed on interleaved stderr (28): fails closed; check-dogfood reports `no-write guard missing result`.
- 28 IN-03 env matrix final `rmtree` can replace the verdict's exit code (28): only with a test that leaves a mode-000 folder; the traceback is printed next to the verdict.
- 28 IN-04 a missing module is reported twice per environment (28): cosmetic count; visible in the matrix output.
- 28 IN-06 empty `ALL_SKIP_OK` allowlist (28): documented hook for a future all-skip case, no behaviour.
- 29 IN-02 fold trailer matched on any body line (29): only a hand-written commit quoting the trailer at a line start; the fold's tree-equality check keeps content, and the status form shows the plan as folded.
- 29 IN-03 a group whose paths cancel out gives an empty commit (29): no content lost; the empty commit shows in `git log`.
- 29 IN-04 one `plan_not_contiguous` hides all status lines (29): read-only report; the refusal is printed by name.
- 29 IN-05 missing-HOME rule differs in the precompact lookup copy (29): behaviour differs only with no HOME set; the lookup reports not found.
- 29 WR-03 follow-up: a repeatable `--merged-ref REF` for the `gsd`/`superpowers` fold forms (29): the forms already refuse the base branch; SKILL.md tells the agent to check the PR first.
- 29.1 WR-12 parent merged outside the chain leaves `base_mismatch` (29.1): fails safe with a named refusal; FLOW-11 live run covers it.
- 29.1 WR-16 two pass-through `sync` layers (29.1): cleanup, no behaviour.
- 29.1 IN-01 `stale_lease` detection depends on the locale (29.1): under another locale the push is reported `push_failed`, still a refusal, nothing pushed.
- 29.1 IN-02 MVP target push sets upstream tracking (29.1): visible in `git status`; no wrong push.
- 29.1 IN-03 `merge-chain` reads the record before the lock (29.1): the `--until`, consent and `no_pr` checks refuse before the lock; the lock still serialises merges.
- 29.1 IN-04 uncaught helper exceptions in the adapter and dogfood helpers (29.1): a traceback is loud, never silent.
- 29.1 IN-05 a fold's backup tag is left out of the record when publish refuses (29.1): the tag itself stays in `refs/tags`; the publish refusal is printed.
- 29.1 IN-07 skill README slightly stale (29.1): wording; README is not agent-facing.
- 29.1 IN-08 `stack_backend` has no setter (29.1): undocumented knob, default path works; settings show prints it.
- 29.1 IN-09 SKILL.md says to commit `.gsd-capabilities.json`, which this repo ignores (29.1): `git add` reports the ignore; the agent sees it.
- 29.1 IN-12 duplicated worktree-list parsing and `head_branch` (29.1): duplication, same behaviour.
- 30 WR-08 one-entry seam used by three test sites (30): no defect.
- 30 IN-03 symlinked host files: second write skipped, next install reports `already` (30): wording only.
- 30 IN-04 post-checkout `GIT_DIR` inferred failure (30): not reproduced.
- 30 IN-05 `.graphifyignore` line added once per project (30): the boundary prints a `commit it` note; a later checkpoint refuses `dirty_tree` by name.
- 30.1 IN-01 "unchanged" outcome for an on, ai-kit-owned host still writes and validates (30.1): idempotent write of the same bytes.
- 30.1 IN-05 chmod 0600 on a file mkstemp already made 0600 (30.1): redundant call.
- 30.1 IN-06 resize hook overrides Textual's private `App._on_resize` (30.1): a Textual upgrade that breaks it fails the wizard PTY tests.
- 30.2 IN-02 `--doctor` loads the Cursor config twice (30.2): duplicate read, same output.
- 30.2 IN-03 `cursor_limit_text` builds the cache path by hand (30.2): on purpose (D-12, the label must create nothing); value labelled inferred.
- 30.2 IN-05 plan 04's added test missing from its file list (30.2): process note.
- 31 WR-04 `check-providers` exits 2 on a relative `HOME`/`XDG_CONFIG_HOME` (31): loud exit with a message.
- 31 WR-05 JSONC drift test counts "both None" as agreement (31): five fixtures, each with a parse result in the reader tests; a reader regression fails those.
- 31 WR-06 remainder: the headless summary prints no pruned count (31): each pruned link is printed on its own line.
- 31 WR-07 `git check-ignore` without `--` (31): the target comes from the repo's own AGENTS.md and the existence check runs first.
- 31 IN-02..IN-05 unused `ReadContext.runner`, an unreachable `ValueError` branch, rtk ban identifier forms, `config_get` `@file:` gap (31): no defect today.

### Skill text (judge mediums and carried lows)

- goal-prompt D6-2 "remove this worktree last" loosely scoped (29): the cleanup lines already limit removal to worktrees the run created and recorded, with a clean-tree check first. (The "remove finished backlog entries and directories" half was fixed in 261106-n8k.)
- goal-prompt D8-3 no rule names the run ledger file (29): the cleanup line says "recorded in a run ledger under tmp/"; an agent picks a file there.
- commit-fold D8-3 merged-PR check sits only in the `range_on_merged_branch` row (29, 29.1, 30): the fold refuses the base branch, and a merged branch shows in `gh pr view`.
- commit-fold D3-1 NEVER list without reasons, no Gotchas section (29.1, 30): style; the rules themselves are stated.
- commit-fold D7-1 evals miss the boundary, plan:pre, wave:pre and spec carry (30): fixture tests cover them; evals are a judge-score item.
- commit-fold D8-4..D8-9, D2-1, D7-2, D1-1, D4-2, D5-1, D6-1 lows (30 round 3, `tmp/judge-30/round3/ai-kit-commit-fold.md`): each either refuses by name or is wording (for example `adapter-guide.md` calls the unit id "the phase number"; the code prints `phase-<NN>`).
- superpowers D8-6 the start boundary's `.graphifyignore` note has no commit rule in `start-step.md` (30): Step 5's `checkpoint --final` refuses `dirty_tree` by name.
- superpowers D8-2 a second boundary refresh in the start block (30): costs time, same result.
- superpowers D8-3 long resume paragraph; D6-1 duplicated wave-fold block; D7-1/D7-2 evals for the unit-brief line, quota stops and round-4 escalation (29.1, 30): readability and judge-score items; the shim and tests cover the behaviour.
- lens-brief D7-1 evals miss the host rule and no-brief cases (30): GSD loads the file by path; `make check-dogfood` checks the wiring.
- spec-execute D8-1 (high, pre-existing detector behaviour): already moved to Phase 32.2 (31-VERIFICATION.md).

### From the wizard fixes after Phase 31 (2026-11-06)

- project-rules agents/cicd/docker D7 no `evals/` directory (judge 95, 90 and 93 of 125, grade C, 0 critical or high; `tmp/judge-rules/`): the module tests cover the checkers; evals are a judge-score item for the Phase 45-46 project-rules rework.
- project-rules cicd medium: "replace the CI line verbatim" while the checker matches only the command's first words; docker lows: the docker-events-* targets are named but never defined, leftover phase history in the body, and the entrypoint lookup uses an unset `$ENTRYPOINT`.
- Several valid, described skills (project-rules all/arch/makefile/precommit, gsd-curated-config, cst-refactor, markdown-to-pdf, some gsd-*) still show an empty description in Claude Code's skill list; the cause is unconfirmed (a host listing budget is a guess) and the real `~/.claude` was not read.
- `skills/ai-kit-gsd-curated-config/.../skill_scan.py` keeps its own description reader beside `setup._read_frontmatter` (a separate skill cannot import tools/setup.py).
- Claude extra-usage segment: the owner asked whether Claude needs a segment like Cursor's extra-spend alert; whether Claude Code exposes extra-usage data to a status line is unverified, so research the data source before building anything.

## Solution

Fix each when its module or skill is next changed; skill-text items go into the Phase 32.x
re-judge batches, which re-run the judge anyway.

## Audit status (2026-11-30)

Read-only audit of this todo against phases 39 to 44.1 (orchestrator, 2026-11-30): PARTLY. It stays pending until every item holds. Per-item evidence:

Verdict: PARTLY
(The todo's own rule: "Fix them when the owning skill or module is next touched". About 55 notes; only
the ones below were checked. Delivered in range: 29.1 IN-09 and commit-fold D8-3 (8777a1b, phase 44.1) and
part of the superpowers D7 evals (7af5a8a, phase 41). Everything on a file untouched in range (see header)
cannot have been delivered by phases 39 to 44.1.)
Items, code and tests:
1. 28 IN-01 `--pushed` trusts an untrusted covering set -- UNCHECKED (owner decision per the note; run_unittest_parallel.py changed in range only for groups/timings/grok, git diff c956680..HEAD)
2. 28 IN-02 guard result regex fails closed -- OPEN (by design) -- evidence: tools/check_dogfood.py:172 still reports "no-write guard missing result"; file untouched in range
3. 28 IN-03 env matrix final rmtree can replace the exit code -- OPEN -- evidence: tools/env_matrix.py:479-481 `finally: shutil.rmtree(scratch)` unguarded; untouched in range
4. 28 IN-04 missing module reported twice -- UNCHECKED (env_matrix.py untouched in range)
5. 28 IN-06 empty ALL_SKIP_OK -- OPEN (by design) -- evidence: tools/time_prepush.py:43 `ALL_SKIP_OK: dict[str, str] = {}`
6. 29 IN-02 fold trailer matched on any body line -- OPEN -- evidence: skills/ai-kit-commit-fold/scripts/fold_adapters.py:245-246 `line.startswith(_TRAILER)` over body lines
7. 29 IN-03 cancelling group gives an empty commit -- UNCHECKED
8. 29 IN-04 one plan_not_contiguous hides all status lines -- OPEN -- evidence: fold_adapters.py:287 raises plan_not_contiguous for the unit (whole report); not re-tested
9. 29 IN-05 missing-HOME rule in the precompact lookup copy -- UNCHECKED (tools/hooks untouched in range)
10. 29 WR-03 repeatable `--merged-ref REF` for gsd/superpowers forms -- OPEN -- evidence: rg `--merged-ref` in skills/ai-kit-commit-fold: no hit; SKILL.md:23-24 (44.1) tells the agent to check the PR itself instead
11. 29.1 WR-12 parent merged outside the chain -> base_mismatch -- UNCHECKED
12. 29.1 WR-16 two pass-through sync layers -- UNCHECKED
13. 29.1 IN-01 stale_lease depends on the locale -- OPEN -- evidence: skills/ai-kit-commit-fold/scripts/flow_git.py:139-140 matches the English "stale info" text
14. 29.1 IN-02 MVP push sets upstream tracking -- UNCHECKED
15. 29.1 IN-03 merge-chain reads the record before the lock -- OPEN -- evidence: flow_merge.py:364 read_record before :371 `with chain_lock(repo)`
16. 29.1 IN-04 uncaught helper exceptions -- UNCHECKED
17. 29.1 IN-05 backup tag left out of the record on publish refusal -- UNCHECKED
18. 29.1 IN-07 skill README slightly stale -- UNCHECKED (commit-fold README.md changed 9 lines in range)
19. 29.1 IN-08 `stack_backend` has no setter -- HOLDS (knob gone) -- evidence: rg stack_backend over skills/ and tools/: no hit; last touched 46d2e4d, phase 29.1 (earlier)
20. 29.1 IN-09 SKILL.md says to commit `.gsd-capabilities.json` -- HOLDS -- evidence: skills/ai-kit-commit-fold/SKILL.md:190-193 "Treat ... `.gsd-capabilities.json` as the repository's ignore rules say ... never force-add them"; 8777a1b, phase 44.1 (loop 44.1 judge fixes)
21. 29.1 IN-12 duplicated worktree-list parsing and head_branch -- OPEN -- evidence: flow_git.py:38 head_branch and flow_merge.py:128 _head_branch; worktree-list parsing in flow_stack.py:101, flow_mvp.py:27, flow_merge.py:139, flow_brief.py:326
22. 30 WR-08 one-entry seam (no defect) -- UNCHECKED
23. 30 IN-03 symlinked host files wording -- UNCHECKED (setup.py untouched in range)
24. 30 IN-04 post-checkout GIT_DIR (not reproduced) -- UNCHECKED
25. 30 IN-05 `.graphifyignore` line once per project -- UNCHECKED; SKILL.md:100 still documents the `note:`
26. 30.1 IN-01 "unchanged" outcome still writes -- UNCHECKED (setup.py untouched in range)
27. 30.1 IN-05 redundant chmod 0600 after mkstemp -- OPEN -- evidence: tools/setup.py:861 `os.chmod(tmp, 0o600)`
28. 30.1 IN-06 override of Textual's private App._on_resize -- OPEN -- evidence: tools/wizard_app.py:1158-1162
29. 30.2 IN-02 `--doctor` loads the Cursor config twice -- UNCHECKED
30. 30.2 IN-03 cursor_limit_text builds the cache path by hand (on purpose) -- OPEN (by design) -- evidence: tools/setup.py:636-642
31. 30.2 IN-05 plan 04 test missing from its file list (process note) -- UNCHECKED (no code item)
32. 31 WR-04 check-providers exits 2 on a relative HOME -- UNCHECKED
33. 31 WR-05 JSONC drift test counts both None as agreement -- UNCHECKED (test file name not located)
34. 31 WR-06 headless summary prints no pruned count -- UNCHECKED (setup.py:4901 _headless_prune_roots seen, summary not read; setup.py untouched in range)
35. 31 WR-07 `git check-ignore` without `--` -- OPEN -- evidence: tests/test_agents_md_links.py:25 `["git", "-C", str(repo_root), "check-ignore", "-q", target]` (31-REVIEW.md:282-294 is this finding); untouched in range
36. 31 IN-02..IN-05 (unused field, unreachable branch, rtk forms, config_get @file:) -- UNCHECKED
Items, skill text:
37. goal-prompt D6-2 "remove this worktree last" loosely scoped -- OPEN -- evidence: skills/ai-kit-spec-goal-prompt/scripts/gp_sections.py:541-542 unchanged wording
38. goal-prompt D8-3 no rule names the run ledger file -- OPEN -- evidence: gp_sections.py:531-532 "recorded in a run ledger under tmp/" (no file named)
39. commit-fold D8-3 merged-PR check only in the range_on_merged_branch row -- HOLDS -- evidence: SKILL.md:23-26 "Before a gsd or superpowers fold, confirm the branch is the intended one and its PR has not merged"; 8777a1b, phase 44.1
40. commit-fold D3-1 NEVER list without reasons, no Gotchas -- OPEN -- evidence: SKILL.md:248-256 (only the first and fourth NEVER lines carry a reason; no Gotchas heading)
41. commit-fold D7-1 evals miss boundary, plan:pre, wave:pre, spec carry -- OPEN -- evidence: skills/ai-kit-commit-fold/evals/evals.json ids :5-:129, rg "boundary" in it: no hit (file grew 56 lines in range, other cases)
42. commit-fold D8-4..D8-9 and other round-3 lows -- OPEN (sample) -- evidence: references/adapter-guide.md:14 still "The adapter's unit id is the phase number"; rest UNCHECKED
43. superpowers D8-6 no `.graphifyignore` commit rule in start-step.md -- OPEN -- evidence: rg graphifyignore in skills/ai-kit-spec-execute-superpowers: no hit; start-step.md:49 dirty_tree refusal only
44. superpowers D8-2 second boundary refresh in the start block -- OPEN (kept, explained) -- evidence: references/start-step.md:35 and :40 (wording from ebb0c1d, phase 30)
45. superpowers D8-3 long resume paragraph -- OPEN -- evidence: SKILL.md:154 still one long paragraph; phase 41 moved the definition to state-management.md#pinned-resume (7af5a8a, 41-01) but did not shorten it
46. superpowers D6-1 duplicated wave-fold block -- UNCHECKED (fold.py checkpoint/ready lines now appear only in references/fold-step.md:45-46; whether that was the duplicated block is not confirmed)
47. superpowers D7-1/D7-2 evals: unit-brief line, quota stops, round-4 escalation -- PARTLY: round-4 HOLDS (evals/evals.json:176-181 escalation-gate before the round 4 dispatch, 7af5a8a phase 41); a flagged-lane quota switch eval exists (:186-189, phase 41) but a quota-stop eval and a unit-brief-line eval were not found -> OPEN
48. lens-brief D7-1 evals miss host rule and no-brief cases -- PARTLY/OPEN -- evidence: .planning/lens-brief/evals/evals.json:16 missing-unit-brief case exists; no host-rule case; last changed 748e076 (phase 30), not in range
49. spec-execute D8-1 (moved to 32.2) -- UNCHECKED (31-VERIFICATION.md:69 sends it to 32.2; no closing record read)
Items, wizard fixes after Phase 31:
50. project-rules agents/cicd/docker have no evals/ -- OPEN -- evidence: no evals/evals.json in any ai-kit-project-rules-* folder (file check at HEAD); Phases 45-46
51. project-rules cicd "verbatim" medium; docker lows ($ENTRYPOINT unset, docker-events, phase history) -- OPEN -- evidence: skills/ai-kit-project-rules-cicd/SKILL.md:269 "verbatim"; skills/ai-kit-project-rules-docker/SKILL.md:72-73 `"$ENTRYPOINT"` with no assignment above (:69-71)
52. Empty descriptions in Claude Code's skill list -- OPEN -- evidence: no record found (cause unconfirmed per the note)
53. skill_scan.py keeps its own description reader -- OPEN -- evidence: skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/skill_scan.py:74 _parse_description, :107 _read_description (file edited in range, reader kept)
54. Claude extra-usage segment -- OPEN (moved to backlog by owner decision) -- evidence: ROADMAP.md:1592-1599 backlog 999.20
Open items: 2, 3, 5, 6, 8, 10, 13, 15, 21, 27, 28, 30, 35, 37, 38, 40-45, 47 (quota-stop and unit-brief evals), 48, 50-54; UNCHECKED: 1, 4, 7, 9, 11, 12, 14, 16-18, 22-26, 29, 31-34, 36, 46, 49.
