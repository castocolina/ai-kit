# Loop 44.2 round 2 fixes: ai-kit-gsd-spec-discuss

Round 2: referee-one A 92.0 with 3 high (2 medium, 1 low), native Opus high A 91.2 (0 high, 3 medium, 4 low).
Not A (D-03: a high finding remains), so every finding is fixed or refuted before round 3.

referee-one:
- D8-1 (high, SKILL.md:310): end-of-range step (4) commits the `state_path` file plus every goal file render
  actually wrote (none on the interactive path or without a prompt; one per contiguous run); every listed path
  must be in the commit.
- D8-2 (high, SKILL.md:71): the snapshot records each `.planning/config.json` and
  `.planning/workstreams/*/config.json` path, its existence and its hash, tracked, untracked or ignored; step 9
  names paths and change types (changed, appeared, vanished), never values.
- D8-3 (high, scripts/edge_floor.py:188): an unclassified row passes only when its whole status, emoji prefix
  dropped, is `unresolved` (`NOT UNRESOLVED` used to pass). Test
  `test_unclassified_row_needs_the_whole_unresolved_status`. Old/new `check` over the 46 committed SPECs
  (`tmp/judge-44.2/discuss/edge_compare_r2.py`): rc pairs (0,0) 40, (1,1) 6, changed 0.
- D7-1 (medium, evals.json:53): edge-jev-absent and edge-blocking-unresolved now carry the go-ahead.
- D5-1 (medium, SKILL.md:401): refuted by a pin (the §6 command sequence,
  `test_one_switch_and_one_restack_per_step_in_order`; refutations file, case "section 6 recipe moved").
- D1-1 (low, SKILL.md:432): the completion-notice rule is folded into the overlap sentence.

native Opus high:
- D2-1 (medium): the end-of-range text has its own heading `## End of range (after the last phase, or at an early
  stop)`; references/spec-step.md points there; step 9 is four bullets.
- D8-1 (medium, SKILL.md:77): step 4 names the `no phase dir` reason and the mtime fallback for an untracked SPEC;
  an uncommitted SPEC is kept and said so.
- D8-2 (low): step 9 split into bullets (step 2 kept: its sentences carry pinned needles).
- D3-1 (low): NEVER item for switching, moving or resetting a branch by hand or editing the stack record.
- D4-1 (low): description's Not-for list adds listing assumptions without writing files; "Two run modes, picked
  once" stays (pinned by `test_description_puts_trigger_phrases_first`).
- D5-1 (medium, end-of-range detail and end report) and D1-1 (low, §1 refusal rows): refuted by pins (refutations
  file: end report, end-of-range order and §1 rows cases). Several long paragraphs were joined onto one line each
  (words unchanged): 509 to 451 lines.
