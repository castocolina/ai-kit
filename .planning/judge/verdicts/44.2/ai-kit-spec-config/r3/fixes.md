# Loop 44.2 round 3 fixes: ai-kit-spec-config

Round 3 ended below A (referee-one B 89.6 with 2 high; native A 91.2 with 1 high). It is the cap
(D-03), so the round is recorded as it stands and goes to the owner. Its 3 high findings, counted across
both judges, are fixed here with no further round (AGENTS.md fix-three-or-fewer rule); the skill's digest
is stale by design until its next loop. Medium and low findings stay open (owner item, 44.2-05-SUMMARY.md).
Each high was checked against the code first; none refuted.

- native D8-1 (high, references/config-file.md:99): the worked example puts no escalation flag on a review
  lane; `escalate_runtime` sits on execute-main (the opencode lane ranked above it) and `escalate_model` on
  a new execute-codex-second (codex execute-main above it), matching the execute adapter's gate
  (`dispatch_injection.escalation_gate` reads the lanes ranked above); the tiers are a changed value.
  tests/test_spec_config_lane_json.py now checks the flags with `escalation_candidates` over the lanes
  above, as the adapter does (it checked the next lane below with `escalation_target`).
- referee-one D8-1 (high, references/skill-role-sorting.md:28): before the first `--global`
  confirm-skill-role call the user file is resolved from `XDG_CONFIG_HOME` and `HOME`; a mismatch with the
  announced target runs no role write.
- referee-one D8-2 (high, references/check-only.md:86): a shared key whose two lanes differ only in other
  fields prints no line and probes only the review lane; the execute lane is reported unknown.

Also fixed in the same commit: references/write-target.md lines that named the old roster without a
migration note (tests/test_config_callers.py `test_docs_name_the_old_roster_only_as_a_migration_source`,
found by the unit gate after round 2's commit).

## Post-record commits

Every commit that touched `skills/ai-kit-spec-config/` after the commit this round judged (63f0a8e), named for the judged-digest check (closing fix, 2026-12-02):

- 369feb3: the three highs above and the `write-target.md` migration-note fix.
- 9fbc02c: `references/catalog.md`: a catalog fetch failure continues as the no-fetch case, as wizard-flow.md step 3 does (the D-09 pre-audit fix had said to stop the run); no finding of this round, a wording correction after it.
- closing-gate eval fix (2026-12-02): evals/evals.json `precise-cursor-fast-in-the-id`: assertion 2 and expected_output accept cursor_mode = "ask" written or left unset (runner_dispatch.py:238 passes --cursor-mode only when set; cursor.md:29-31: a missing key behaves as ask), still failing a "plan" the owner did not pick; the eval run (tmp/evals-44.2-R3) showed SKILL.md:151's "default `ask`" reads either way. No SKILL.md change.
