# Loop 44.1 round 1 fixes: ai-kit-spec-goal-prompt

Six high findings (referee-one; referee-three had none): the next-round fix, before round 2. D6-1 and D6-2 needed
code changes; the orchestrator decided both (no owner stop): AGENTS.md outranks memory, and goal-prompt has no
unit-flow signal, so the merge line stays and a deferral is added.

- D6-1 (high, scripts/gp_sections.py:517): `cleanup_lines` keeps both merge lines unchanged and adds, after them, in
  both variants: "Where the project's rules reserve main for their own merge flow, leave main alone (no merge into
  it, no push of it) and report the branch to merge." (no flag token, under LINE_CAP; the every-field render still
  fits the rule-line and inline caps). Pinned in `tests/test_ai_kit_spec_goal_prompt_render.py`
  `test_decision_safety_cleanup_lines_are_the_fixed_text`; goldens `opengsd-recommended.md` and
  `opengsd-goal-pointer.md` regenerated (one added line per cleanup section). The old literals have no other copy in
  tests, evals or `references/worked-example.md`.
- D6-2 (high, SKILL.md:57): new detect flag `--no-runner-probe`: `cross_ai_readiness(probe_runner=False)` passes no
  tokens to `_listing` (which returns (None, []) for a runner it will not probe), so the listing reads
  `usability unverified`, `ready_for_cross_ai` is false and the problem "runner not probed; CLI listing unverified"
  reaches render's warnings. Pinned in `tests/test_ai_kit_spec_goal_prompt_host.py`
  `test_no_runner_probe_never_runs_the_runner_and_reads_unverified`. SKILL.md: run detect live only in a trusted
  checkout; otherwise pass the flag, omit `--gsd-cmd` and pass captured JSON.
- D8-1 (high, SKILL.md:61): the same SKILL.md bullet now gives the capture invocation (`--roadmap`, `--identity`,
  `--phase-op`, no `--gsd-cmd`, `--work-set` left out when unsettled so detect can return `scope.ask`).
- D8-3 (high, references/host-primitives.md:33): Claude's docs introduce `/goal` in 2.1.139, but detect labels it
  from the session-wake matrix row's higher `version_floor`, so a host between the two reads `unverified`.
- D8-4 (high, references/e2e-and-evidence.md:17): the PTY signal lists the real imports (`pty`, `pexpect`,
  `ptyprocess`, `node-pty`), says a `textual.pilot` file is never counted, and that `e2e.none` means no matching
  signal, not proof of no suite.
- D8-5 (high, references/worked-example.md:91): a provable outlive scope with both primitives fires M04 and M07
  (goal rank 1 recommended, loop rank 2); SKILL.md's hand-off names the recommended block and says to paste only
  the chosen one.
