# Loop 44.1 round 3 fixes: ai-kit-gsd-spec-discuss

Three high findings (referee-one; referee-three had none), fixed under the 3-or-fewer rule; round 3 was the last
round, so no further round.

- D8-1 (high, SKILL.md:145): with an empty `FOLD_PY` and `phase_dir: null`, the workflow does not create the
  directory, so after the go-ahead the agent creates only the validated `expected_phase_dir` (under `<root>`),
  re-runs `init.phase-op`, and only then enters spec. File: SKILL.md.
- D8-2 (high, scripts/edge_floor.py:188): the round-2 rule matched a word anywhere in the status, so
  `not covered` passed. The whole status, its emoji prefix dropped, must now be one of covered, backstop or
  dismissed (`_resolved`). The fixture `tests/fixtures/spec_discuss/edge_classified_rows-SPEC.md` gains a
  `not covered` / `still open` row, refused in `test_compare_refuses_classified_rows_left_open`. The old/new run
  over the 46 committed SPECs is unchanged: only `.planning/milestones/v1.3-phases/16.1-hardening/16.1-SPEC.md`
  newly fails (not edited). Files: the script, the test, the fixture.
- D8-3 (high, SKILL.md:209): the discuss commit counts only when its result is `committed` and
  `git show --name-only HEAD` lists both CONTEXT and DISCUSSION-LOG; only then the checkpoint goes and the phase
  counts as discussed. On `skipped`, a partial commit or a failure, the checkpoint stays, the real state is
  reported and the run stops before the next phase or the goal render. File: SKILL.md.
