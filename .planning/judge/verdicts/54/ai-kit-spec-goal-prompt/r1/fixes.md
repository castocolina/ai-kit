# Round 1 fixes

Logical commit subject: `Keep configured runner options out of goal instructions and correct fallback examples`

Commit lookup: `git log --format='%H %s' -- .planning/judge/verdicts/54/ai-kit-spec-goal-prompt/r1/fixes.md`. The skill digest is stale by design until its next judge loop.

- D1-1: Refer from the hand-off to the eligibility conditions in section 3 while retaining the workflow skips and saved-block check.
- D7-1: Make the same-host control evidence ScheduleWakeup, and check the long-objective pointer under the unavailable heading separately from the plain copy block.
- D8-1: Correct the golden line citations, recommendation and hand-off: only the plain block is pasteable in this fixture.
- D8-2: When a flagged runner command is truncated, direct the run to the complete configured command rather than displaying a runnable-looking prefix. Cover an option before the script path and retain the autonomous flag guard.
