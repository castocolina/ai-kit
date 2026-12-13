# Loop 44.2 round 2 fixes: ai-kit-spec-goal-prompt

Round 2 was below A (referee-one B 87.2 with 4 high; native Opus high A 93.6, no high). Every finding of both
judges is fixed or refuted before round 3, the last round.

## referee-one

- D8-1 (high, SKILL.md:47): §1 input 1 says `scope.ask` is set only in a mixed or empty checkout; otherwise
  the agent asks for the phases or plan files itself, proposing the unfinished `scope.phases` or the
  `scope.order` plans, and never renders before the work set is settled. New eval
  `edge-open-work-set-one-framework` and test `test_open_work_set_in_a_plans_only_checkout_has_no_scope_ask`.
- D8-2 (high, scripts/goal_prompt.py:439): code. `_for_target` trusts the current host only when it is a known
  runtime (`gp_host.HOST_BINARY`), so the spec CLI's literal `unknown` and a null host both label autonomous
  `unverified` with the manual plain block. Test `test_an_unknown_current_host_never_verifies_autonomous`.
- D8-3 (high, scripts/gp_sections.py:370): code. The `/loop` line now says: once DONE WHEN holds or a STOP IF
  ends the run, cancel this loop, then stop and report (the scheduled-task page: a fixed-interval loop is
  cancelled on request; Esc does not stop it). Test `test_loop_block_types_the_loop_command_only_for_the_loop_
  row` updated; strategy-matrix loop section.
- D8-4 (high, references/owner-run-rules.md:45): the length-refusal text now says an explicit
  `turn_cap: null` stays as it is, because removing the key would bring back the default cap.
- D6-1 (medium, SKILL.md:176): the hand-off says the answers cannot turn the merge off; on a no-merge request
  it stops before the hand-off, or the user adds a main-reserving project rule, which the rail honours. No
  renderer input is added (no new feature in this phase; the merge default stays the loop 44.1 decision).
- D7-1 (medium, unrecognized-e2e smoke.sh:5): the fixture ships the CLI as `tally.sh` (a shell script, so the py-compile hook writes no
  `__pycache__` into the fixture), listed in the eval; the eval test
  runs `scripts/smoke.sh` and asserts exit 0 and `1 passed, 0 failed` while detect still reports no command.
- D7-2 (medium, evals.json:7): every eval that relies on the current host pins it ("this session runs in
  Claude Code") in its prompt.
- D5-1 (low): the render step reads worked-example.md only when a key is unclear or before quoting the golden
  excerpt.
- D4-1 (low): the description drops the internal label list and the strategy count.
- D1-1 (low): partly refuted. The Unverified list is pinned (recorded run in round 1: a pointer line in its
  place fails two skilltext tests); the repeated pasted-block line in Evidence and limits is folded into the
  Unverified item.

## native Opus high

- D1-1 (low): the pasted-block line folded into the Unverified item; the calling-skill paragraph merged into
  §1's first sentence (it keeps the pinned "its answers replace the four questions").
- D3-1 (low): the jev ladder moved to §1, where a gray area while settling the inputs meets it; the NEVER item
  keeps the reasoned prohibition and points to §1.
- D4-1 (low): as referee-one D4-1 (intent instead of labels).
- D5-1 (low): as referee-one D5-1.
- D8-1 (medium): as referee-one D8-1.
- D8-2 (medium): after a rerender the agent removes the superseded file when this run wrote it and it is
  uncommitted, else names the current path, and hands off only the new path.
- D8-3 (medium): e2e-and-evidence.md re-checked the markers on 2026-11-30: `unittest` under Python 3.15.2 exits
  5 with `NO TESTS RAN`; `node --test` under Node 24.21.0 exits 0 with `tests 0` when no file matches but
  counts an empty test file as one passing test; the `go test` and shell-harness rows carry no recorded version;
  confirm a marker live for another version.
