# Loop 44.2 round 3 fixes: ai-kit-spec-execute-superpowers

Round 3 ended below A (referee-one B 89.6 with 3 high; native A 94.4 with 0 high). It is the cap
(D-03), so the round is recorded as it stands and goes to the owner. Its 3 high findings, counted
across both judges, are handled here with no further round (AGENTS.md: 3 or fewer are fixed in the
skill's own files); the skill's digest is stale by design until its next loop. Medium and low findings
stay open (owner item, 44.2-07-SUMMARY.md). SKILL.md body words: 3954 before, 3951 after (the added
clause is paid for by two cut restatements in Step 0).

- opencode:router-env/my-referee-one D8-1 (high, SKILL.md:257): fix-loop rounds 1-3 resume that same
  agent, or a fresh one on the same pair when the host cannot message it. This is the route the
  installed superpowers 7.0.2 `subagent-driven-development/references/fix-loop.md` itself gives
  ("If your harness cannot send another message to a live subagent, dispatch a fresh implementer
  carrying the brief path, the report-file path, and the findings"; read 2026-12-02).
- opencode:router-env/my-referee-one D8-3 (high, references/quota-wake.md:30): the wake prompt's step 5
  branches on the FIX_ROUND that Restore printed. Round 0 continues at "2. Handle the report"; rounds
  1 to 5 rejoin that round in fix-loop.md (check the appended fix report's tests, command and output,
  run the scoped re-review with the open findings from PROMPT_FILE's objective and TASK_BASE as
  FIX_BASE, append the ledger line) without incrementing FIX_ROUND. TASK_BASE is recorded before every
  implementer dispatch (SKILL.md Step 3 "Record BASE"), so it is the head the previous review saw.
- opencode:router-env/my-referee-one D8-2 (high, references/dispatch-external-cli.md:174): not fixed
  here; it needs new transport behaviour in shared code (`lane_transport.py` lives in
  ai-kit-spec-review, so a change there also touches that skill). Filed as backlog 999.61 (execute
  transport records scoped per task, with the two-task verified-resume test the judge asks for). The
  limit stays latent: every runtime's session label in `cross-ai.mjs` reads unverified, so every
  execute dispatch is a fresh subprocess today, and the reference already tells the agent to report a
  `resume` on a task's first dispatch.

Pinned in `tests/test_ai_kit_spec_superpowers.py`
(`test_wake_of_a_fix_round_rejoins_its_scoped_re_review`). Fix commit: the commit that adds this file.

## Post-record commits

Every commit that touched `skills/ai-kit-spec-execute-superpowers/` after the commit this round judged (94973b9), named for the judged-digest check (closing fix, 2026-12-02):

- 45f0b5e: D8-1 and D8-3 above, D8-2 deferred (the commit that added this file).
