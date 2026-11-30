# Loop 44.1 round 2 fixes: ai-kit-spec-goal-prompt

Four high findings (referee-one; referee-three had none): the next-round fix, before round 3. The orchestrator
decided all four; the merge-line decision of round 1 stands.

- D8-1 (high, SKILL.md:116): text only. The `push_after_fold` answer now says what the rail does: fold, push the
  working branch, merge into the main checkout and push that; and the next rail line, in both variants, leaves main
  alone where the project's rules reserve it for their own merge flow and reports the branch to merge. File:
  SKILL.md.
- D8-2 (high, scripts/gp_sections.py:128): `CREATE_FIRST` now reads "No e2e command was detected. The first task,
  before any feature plan, checks for an existing suite that launches the real app and reuses it; if none exists,
  it creates one that passes." Copies updated in `tests/test_ai_kit_spec_goal_prompt_variants.py` and
  `tests/test_ai_kit_spec_goal_prompt_render.py`; no golden or eval holds it.
- D8-3 (high, scripts/gp_sections.py:356): `plain_block(path, timer)` promises "The OS-timer wake of QUOTA A
  (<timer>) re-enters this session." only when the strategy carries detect's OS-timer row; otherwise it says "No
  wake primitive was seen on this host: resume this session by hand." (`gp_render` passes the strategy's
  primitive; `loop_block` passes its own). Pinned by
  `test_rendered_plain_block_promises_a_wake_only_with_a_timer_row` and the updated
  `test_loop_block_is_a_plain_paragraph_for_an_os_timer_or_no_primitive` in
  `tests/test_ai_kit_spec_goal_prompt_strategies.py`; goldens unchanged.
- D8-4 (high, SKILL.md:65): the exit-2 rule now applies to a `phases:` work set only; without a work set detect can
  return `scope.ask` with exit 0 (also in a mixed checkout), and the captures are asked once the user picks GSD
  phases. File: SKILL.md.
