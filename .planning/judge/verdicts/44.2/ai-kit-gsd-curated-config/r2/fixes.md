# Loop 44.2 round 2 fixes: ai-kit-gsd-curated-config

Round 2 (judged at 93a8be7): referee-one B 88.8 (4 high), native Opus high B 87.2 (0 high). Below A, so
every finding is fixed (or refuted, or sent to the backlog as a new feature) before round 3.

referee-one:
- D1-1 (low): Common mistakes rows are pinned by `test_common_mistakes_ask_the_cascade` (section read
  from SKILL.md); kept. The failure-state bullets moved to references/commands.md "Failure states"
  instead (body length).
- D5-1 (medium): the failure states and the trusted-roots body moved to references; the pi session-steer
  bullet stays (pinned, refuted in round 1 by `refute_pi_steer.py`).
- D6-1 (medium): v1 only when the user asks for it by name and the target has no config or the user
  confirms v2 never ran it; unknown provenance uses v2 (Scope row, v1-path.md).
- D7-1 (medium): the router eval asserts the first-turn execution question and no real apply separately
  from the conditional router_backed result.
- D8-1 (high): Step 4 says `apply` does not check `cross-ai.mjs.new` and re-asks when one appeared or
  changed after the dry run; enforcing it in code is backlog 999.60.
- D8-2 (high): commands.md's resolver-mismatch branch stops with a plan-only report.
- D8-3 (high): v1-path reads `workflow.cross_ai_command` back after a degraded `apply-execution` and
  reports no hook, a retained hook or unverified.
- D8-4 (high): Step 6 says the fingerprint binds the `<local-gsd-tools>` placeholder, not the gsd-tools
  it resolves to, and says so in the question; a separate installer approval is backlog 999.60 (`--require`
  only adds ids today, `cli.py:781`).

native:
- D1-1 (low): router_backed sentences pinned (refuted, `refute_pinned.py` plant 2).
- D2-1 (low): Step 3 parts labelled 3a header, 3b choices, 3c removals, with its checkpoint.
- D3-1 (low): the v1 NEVER item carries its reason inline.
- D4-1 (low): the description excludes user-level GSD defaults (the "dry run before any write" wording
  was not taken back: referee-one flagged it in round 1).
- D5-1 (medium): failure states and trusted roots moved (above); pi steer pinned.
- D5-2 (low): runner.md "Failure ladder" already states the retry precedence inline; the sibling link is
  only for the one-time migration. No change.
- D6-1 (low): an apply fingerprint is a new feature: backlog 999.60.
- D7-1 (low): the two bundled assertions are split.
- D7-2 (low): three internal-name positives replaced by need-only prompts (one with a typo).
- D7-3 (low): commands.md now points at v1-path.md's command block instead of `--help`.
- D8-1 (medium): Step 6 states the id mapping of `followup_ids` (effort.* -> effort_sync; codex
  model_overrides.* -> installer).
- D8-2 (low): a fill-in consent question template in docs-and-cascade.md "Network consent".

SKILL.md: 461 lines, 5184 body words before; 445 lines, 5025 body words after.
