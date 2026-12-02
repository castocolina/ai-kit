# Loop 44.2 round 3 fixes: ai-kit-spec-review

Round 3 ended below A (referee-one B 88.8 with 4 high; referee-three B 88.0 with 0 high). It is the
cap (D-03), so the round is recorded as it stands and goes to the owner. Four highs exceed the
fix-and-continue limit of three, so no rule covers them and no further round runs. On the phase
close-out each high was checked against the code and fixed as a defect (the owner's "fix
everything necessary", 2026-11-30), or put in the check-live form where it rests on an unverified
vendor fact; the skill's digest is stale by design until its next loop. Medium and low findings
stay open (owner item, 44.2-09-SUMMARY.md). SKILL.md body words: 6402 before, 6399 after (two
restated "ask yourself" sentences and a repeated "do not reconstruct" line pay for the new text).

- opencode:router-env/my-referee-one D8-1 (high, SKILL.md:138): verified true (Step 0.7's
  config-status took `<CODEBASE_ROOT>` with no labeled-set rule, while lane-failure.md and
  cross-ai-dispatch.md each name the first document's root for their own commands). Step 0.1 now
  states it once for the whole skill: every `--cwd` and `git -C` takes one directory, for a
  labeled set the first document's root; the set itself goes only into prompts.
- opencode:router-env/my-referee-one D8-2 (high, SKILL.md:370): verified true.
  `review_reports.report_status` reads any Status value starting `failure` (a bare `Failure`
  included) as failure, but Step 2's table matched only `Failure — <reason>`, so a bare Failure in
  a raw report fell to "any other text" (Issues Found). A new row makes a bare `Failure` or any
  value starting `Failure` terminal in raw and merged mode alike, surfacing the text after it or
  `reviewer reported Failure with no reason`.
- opencode:router-env/my-referee-one D8-3 (high, references/cross-ai-dispatch.md:414): verified
  true (the re-invoke removed `.exit` and wrote `.running` as two steps, before any lock). The
  re-invoke now claims the attempt in one atomic rename, `mv -- iter<N>-<key>.exit
  iter<N>-<key>.running`, after the `not_before` check; when the rename fails another invocation
  already claimed or ran the attempt, and this one leaves every file alone and ends. The merge
  lock between sibling lanes is unchanged.
- opencode:router-env/my-referee-one D8-5 (high, references/lane-capabilities.md:18): not checked
  against the managed-MCP page in this close-out, so it is the check-live form: both notes
  (lane-capabilities.md and cross-ai-dispatch.md) now say it is unverified whether an exclusive
  `managed-mcp.json` policy makes Claude Code refuse `--strict-mcp-config` at startup, tell the
  agent to check the deployment's managed MCP setting live, and report a claude lane that exits at
  startup naming the policy or the flag to the owner as a configuration failure, never rerunning
  it without the flag or around the policy.

Tests: `tests/test_cross_ai_docs_text.py` `SpecReviewRound3Highs` (one test per high; D8-2 also
runs `report_status` on a bare Failure). Fix commit: the commit that adds this file.

## Post-record commits

Every commit that touched `skills/ai-kit-spec-review/` after the commit this round judged (100e8bb), named for the judged-digest check (closing fix, 2026-12-02):

- da48c1e: D8-1, D8-2, D8-3 and D8-5 above (the commit that added this file).
