# Loop 44.2 round 3 fixes: ai-kit-spec-goal-prompt

Round 3 was below A with five highs (referee-one 4, native 1). The owner added a fourth, last round (D-10,
2026-11-30): every round-3 finding is fixed or refuted, a native pre-audit runs (D-09), then round 4.

## referee-one

- D8-1 (high, goal_prompt.py:440): worded to verify, not claim. SKILL.md §4: an unlabelled `/gsd-autonomous`
  means only that the target is the current host and the project is OpenGSD; before the hand-off the agent
  checks that this session lists `/gsd-autonomous`, else says it is not seen and points to the plain block.
- D8-3 (high, SKILL.md:130): code. `choose_path` applies the git-ignore guard to every directory whose top
  folder is `tmp` (default or explicit, `./tmp` too); render prints `committable` (false for an ignored path)
  and the hand-off offers a commit only when it is true. Tests `test_an_explicit_tmp_output_dir_needs_tmp_git_
  ignored_too` (skilltext) and `test_free_text_output_dir_is_committable_and_tmp_is_not` (evals);
  `test_explicit_out_dir_is_used_when_repo_relative` now uses a committable folder (it encoded the bypass).
- D8-4 (high, strategy-matrix.md:90): the loop section says Esc does not cancel a fixed-interval loop, the
  host expires a recurring task after 30 days, cited at code.claude.com/docs/en/scheduled-tasks (checked
  2026-11-30). Test `test_loop_prose_names_the_cancel_and_the_thirty_day_expiry`.
- D8-5 (high, gp_sections.py:564): code. With a turn cap the last STOP IF line reads "In every case but the turn
  cap, which ends the whole run: park the item, continue independent work, then report." Test
  `test_stop_lines_never_let_the_turn_cap_park_and_continue`; goldens regenerated (that line only).
- D6-1 (medium): code. New owner field `leave_main` (validated like `push_after_fold`): the cleanup rail merges
  nothing into main, pushes nothing (or only the working branch with `push_after_fold`), reports the branch and
  keeps it. Default unchanged. Test `test_leave_main_cleanup_never_merges_and_keeps_the_branch`; documented in
  SKILL.md §3/§4, owner-run-rules.md, README.
- D7-1 (medium): eval `precise-free-text-task-output-dir` (free work set, explicit `notes/goals`, committable,
  plain block wording) and its test.
- D8-2 (medium): §2 says what to do when the GSD install cannot answer `runtime-identity` or `init.phase-op`:
  stop retrying, relay the unknown facts (`gsd-unproven`, unknown plan counts) and render with that result.
- D1-1 (low): the sibling-import rule moved from NEVER to a maintainer note in README.md.
- D4-1 (low): description trimmed (one intent sentence before the near misses).

## native Opus high

- D5-1 (high, evidence.md:81): the History note points to SKILL.md §1. Test `test_skill_md_section_pointers_in_
  references_resolve` checks every `SKILL.md §N` pointer in the references and the ladder's place.
- D1-1 (medium): as referee-one D1-1.
- D8-1 (medium): input 4 states its default (none, `"mockups": []`), so an unstated mockup input is settled.
- D8-2 (medium): the UTF-16 observation is marked reverse-engineered with no recorded date, with a live check.
- D3-1 (low): the Gotchas pointer line now says what goes wrong for each trap.
- D2-1 (low): the tool-list bullet moved into §0 step 3. The `## Evidence and limits` heading stays (refuted by a
  recorded run: `rg -n "Evidence and limits" tests/test_ai_kit_spec_goal_prompt_skilltext.py` shows line 262
  `section = "\n".join(_section(skill, "Evidence and limits"))` and line 263 asserting `references/evidence.md`
  in it; `_section` raises StopIteration when the heading is gone, so deleting it fails that pinned test).
