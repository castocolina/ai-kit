# Loop 44.2 round 4 fixes: ai-kit-spec-goal-prompt

Round 4 (the owner's one extra round, D-10) ended below A: referee-one B 89.6 with 4 high, native A
94.4 with 0 high. Four highs exceed the fix-and-continue limit of three, so no rule covers them
and no further round runs (the D-10 override was for one round only). On the phase close-out each
high was checked against the code and fixed as a defect (the owner's "fix everything necessary",
2026-11-30), with no judge round; the result stays recorded as it stands and goes to the owner, and
the skill's digest is stale by design until its next loop. Medium and low findings stay open
(owner item, 44.2-01-SUMMARY.md).

- opencode:router-env/my-referee-one D6-1 (high, SKILL.md:74): detect and render no longer share the
  fixed `tmp/goal-detect.json` and `tmp/goal-answers.json`. Section 2 makes a run-owned folder
  (`mktemp -d tmp/goal-run-XXXXXX`, printed and typed back as `<run dir>`), detect writes
  `<run dir>/detect.json`, section 3 writes `<run dir>/answers.json` and render reads both from it;
  only that folder is removed after the hand-off, never the rendered goal file.
- opencode:router-env/my-referee-one D8-1 (high, SKILL.md:192): verified true. With `strategy`
  `goal` on an OpenGSD scope whose host has no goal primitive, M02 drops the request and M02b's
  `autonomous` is the sole recommendation (pinned already by
  `test_M02b_opengsd_requested_goal_without_goal_is_dropped`). Section 4 now says: when that
  render still recommends `autonomous` (the request is in `dropped`), no usable block exists; say
  so, hand off nothing to paste, and offer only a manual resume or the install check. An answers
  field that excludes `autonomous` outright would be new behaviour; the report branch is the
  judge's own alternative.
- opencode:router-env/my-referee-one D8-2 (high, references/strategy-matrix.md:61): verified true
  (`gp_sections.plain_block` said the OS-timer wake "re-enters this session" for any detected row).
  Code: the plain block now reads "Resume this session by hand unless the OS-timer wake of QUOTA A
  (<row>) is armed; only then does that wake re-enter this session", and the plain wrapper
  (`gp_render.WRAPPER_PLAIN_TIMER`) and the M09 reason (`gp_matrix._reason`) say the same. The
  matrix text drops "never left with only an unverified command" for the manual-resume wording.
- opencode:router-env/my-referee-one D8-3 (high, references/worked-example.md:51): verified against
  the installed gsd-core 1.22.0 `workflows/autonomous.md` (read 2026-12-02): it drops complete
  (verification passed) and Deferred Verification phases from its queue, and `--only`, or a `--to`
  run that leaves milestone phases incomplete, skips the lifecycle (audit, complete, cleanup).
  strategy-matrix.md now states these skips with that source, says "each verified" covers the
  phases the workflow runs, and tells the agent to report an unmet re-verify or cleanup request
  before the hand-off and offer `goal`/`loop` or the deferred phase's recorded command;
  worked-example.md and SKILL.md section 4 point there.

Tests: `tests/test_ai_kit_spec_goal_prompt_skilltext.py` `TestRound4Highs` (one test per high);
the plain-block needles in `test_ai_kit_spec_goal_prompt_strategies.py` and
`test_ai_kit_spec_goal_prompt_cli.py` follow the new wording. No golden changed (no golden holds a
plain block). SKILL.md: 257 to 261 lines, 3000 to 3076 body words (cap 300 lines held; D-11's
no-growth rule covers plans 05 to 11, not this pilot). Fix commit: the commit that adds this file.

## Post-record commits

Every commit that touched `skills/ai-kit-spec-goal-prompt/` after the commit this round judged (155c13c), named for the judged-digest check (closing fix, 2026-12-02):

- 05ee055: D6-1, D8-1, D8-2 and D8-3 above (the commit that added this file).
