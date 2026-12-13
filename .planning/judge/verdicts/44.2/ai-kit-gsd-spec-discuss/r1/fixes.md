# Loop 44.2 round 1 fixes: ai-kit-gsd-spec-discuss

Round 1 at 28fdd12: referee-one B 87.2 (4 high, 4 medium, 2 low), native Opus high B 88.0 (0 high, 5 medium,
7 low). Below A (D-03), so every finding is fixed or refuted before round 2.

referee-one:
- D8-1 (high, SKILL.md:145): step 9 now says the no-write rule covers this skill's writes, and that GSD's loader
  can normalize a legacy config during the queries; the snapshot is taken before step 4's first GSD command and the
  changed files are named at any earlier stop (a preflight refusal) too.
- D8-2 (high, SKILL.md:97): the where-am-I filter applies to automatic proposals only, uses step 4's freshness
  rule on the owning ref (`git log -1 --format=%ct <unit branch> -- <path>`), never drops an explicit pick, and
  ends before the preflight when nothing is left.
- D8-3 (high, SKILL.md:165): with the unit flow off, `git.branching_strategy` must be `none` before the first
  write (gsd-core 1.22.0 `bin/lib/commands.cjs` creates or switches the phase branch on commit otherwise); else
  stop, changing no config.
- D8-4 (high, references/spec-step.md:22): without `text_en` non-English requirements can classify to fewer
  shapes; the Interview Log records the actual unclassified rows.
- D8-5 (medium, SKILL.md:297): end-of-range step (4) counts only as `committed` with both paths; otherwise stop
  before the restack and report the uncommitted files.
- D6-1 (medium, SKILL.md:194): before the workflow updates an existing SPEC, CONTEXT, DISCUSSION-LOG or shared
  planning file, its path must be clean; else show the owner and stop.
- D7-1 (medium, evals.json:17): precise-auto-mode now carries the go-ahead; new precise-auto-mode-waits-for-go-ahead.
- D5-1 (medium, SKILL.md:170): refuted by a pin (the §1 refusal rows; tmp/judge-44.2/refutations-ai-kit-gsd-spec-discuss.md,
  case "section 1 refusal rows moved", six test_flow_docs.py failures).
- D1-1 (low, SKILL.md:334): §3 points to §0 step 3 for calling jev and its approval.
- D4-1 (low, SKILL.md:3): description leads with the user's request; internal mechanics removed.

native Opus high:
- D8-1 (medium, SKILL.md:145): the snapshot moved to step 4, saved to `<tmp>-snapshot.txt`; step 9 only compares.
- D6-1 (low, SKILL.md:145): the snapshot names its files (`git ls-files -- .planning/config.json
  '.planning/workstreams/*/config.json'`).
- D8-2, D8-3, D8-4 (medium): the todo threshold, the advisor-mode condition and spec-phase's missing `--ws`
  parsing are dated in SKILL.md Evidence (gsd-core 1.22.0, read 2026-12-01); the todo rule reads the workflow's
  own threshold.
- D3-1 (low): the NEVER key line states why (printed ledger, committed and pushed logs).
- D4-1 (low): description (as above), keeping the pinned "Two run modes, picked once" after "Use when".
- D5-2 (low): `references/log-formats.md` path.
- D7-1 (low): one noisy positive trigger query and a list-assumptions-only negative.
- D1-1 (low, end report), D2-1 (low, branch checks a-e) and D5-1 (medium, refusal rows, §6 steps, end report):
  refuted by pins (refutations file: end report, §6 recipe, deferred order and §1 rows cases).
