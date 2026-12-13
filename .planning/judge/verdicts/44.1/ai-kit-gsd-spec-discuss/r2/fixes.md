# Loop 44.1 round 2 fixes: ai-kit-gsd-spec-discuss

Five high findings (referee-one; referee-three had none): the next-round fix, before round 3. The orchestrator
decided to fix all, the script finding included.

- D6-1 (high, SKILL.md:127): the summary step now snapshots `git status --porcelain` and `git hash-object` of each
  planning `config.json` before step 2's first GSD query, and names only files whose bytes changed since then as
  GSD's normalization. File: SKILL.md.
- D8-1 (high, SKILL.md:54): the phases root `<root>` comes from `init.phase-op` of the roadmap's first phase right
  after the roadmap query and before range selection; both `phase_range.py` examples pass `--phases-root <root>`;
  each selected phase's own `init.phase-op` must point under `<root>` before any unit start. Files: SKILL.md,
  `tests/test_ai_kit_gsd_spec_discuss.py` (two pinned sentences).
- D8-2 (high, scripts/edge_floor.py:181): `compare` now refuses a classified row unless its status is covered,
  backstop or dismissed and its Resolution is non-empty (`classified_not_resolved`); unclassified rows keep the
  `⚠ UNRESOLVED` rule. `dismissed` is accepted because gsd-core's spec-phase workflow defines it with a required
  reason (`workflows/spec-phase.md` 349, 444) and 114 committed rows use it. Old/new `check` over the 46 committed
  SPECs (`tmp/judge-44.1/edge_compare.py`): one newly fails, `.planning/milestones/v1.3-phases/16.1-hardening/
  16.1-SPEC.md` (classified rows concurrency R14, empty R16, empty R5 left `⚠ UNRESOLVED`); not edited. Pinned by
  `test_compare_refuses_classified_rows_left_open` with the fixture
  `tests/fixtures/spec_discuss/edge_classified_rows-SPEC.md`. Files: the script, the test, the fixture.
- D8-3 (high, SKILL.md:204): the discuss commit replaces only the commit command of the workflow's `git_commit`
  step; after it succeeds the phase's `DISCUSS-CHECKPOINT.json` is removed as the step does, and kept on a failed
  commit or a stop. File: SKILL.md.
- D8-4 (high, references/analyzer-brief.md:54): the brief no longer says the assumptions workflow skips the SPEC
  and CONTEXT; it carries the locked requirements forward and passes the locked HOW decisions with their ids.
  File: `references/analyzer-brief.md`.
