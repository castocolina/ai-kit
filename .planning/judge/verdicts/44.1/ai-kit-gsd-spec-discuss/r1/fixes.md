# Loop 44.1 round 1 fixes: ai-kit-gsd-spec-discuss

Five high findings (referee-one; referee-three had none): the next-round fix, before round 2. D8-3 needed a script
change; the orchestrator decided to fix it (no owner stop) after the real failure payload was captured.

- D8-1 (high, SKILL.md:121): the pre-run summary step now says GSD's own loader may already have rewritten a legacy
  config during steps 2 to 8; the agent runs `git -C <REPO> status --porcelain` and names any changed config file in
  the summary as GSD's normalization, kept or reverted by the owner before the go-ahead. File: SKILL.md.
- D8-2 (high, SKILL.md:92): the branch checks now treat a run as workstream-scoped also when GSD selected a
  workstream itself (`phase_dir` or `expected_phase_dir` outside `<REPO>/.planning/phases`), refuse such a phase,
  and never create a root stand-in: a `deferred` line in a workstream-scoped run stops the run. File: SKILL.md.
- D8-3 (high, scripts/phase_range.py:108): `_phase_list` refuses a payload with an `error` key (GSD's failure
  payload still carries `phases: []`) and `main` exits 2 with the error's message. Evidence: `query roadmap analyze`
  in a scratch project with no ROADMAP.md printed `{"error": "ROADMAP.md not found", "milestones": [], "phases": [],
  "current_phase": null}` (exit 0); with a ROADMAP.md the success payload had no `error` key (gsd-core
  `bin/lib/roadmap.cjs` line 585 is the only analyze error output). Pinned by
  `tests/test_ai_kit_gsd_spec_discuss.py` `test_malformed_roadmap_exits_2` with the fixture
  `tests/fixtures/spec_discuss/roadmap_analyze_missing.json`. SKILL.md step 4 says to stop on that error and to end
  on an empty selection before any per-phase query. Files: `scripts/phase_range.py`, SKILL.md, the test, the
  fixture.
- D8-4 (high, SKILL.md:160): a reused or new SPEC must be tracked and unchanged before discuss
  (`git ls-files --error-unmatch` and an empty `git status --porcelain -- <SPEC>`); otherwise the agent shows the
  path and stops, never staging the owner's edits. File: SKILL.md.
- D8-6 (high, SKILL.md:248): the end-of-range order now says render never overwrites (a re-render gets a `-2`,
  `-3` suffix): use the printed path, check it is untracked before step (2), leave earlier goal files alone; a
  refusal on a modified tracked file still stops. File: SKILL.md.
