# Loop 44.2 round 3 fixes: jev-fast-decision

Round 3 ended below A: referee-one B 88.8 (0 critical, 2 high, 4 medium, 4 low), native Opus high A 92.8
(0 critical, 0 high, 5 medium, 3 low). Round 3 is the cap (D-03), so the result stands as recorded and goes
to the owner. The round left 2 high findings across the judges (3 or fewer), so they are fixed in the
skill's own files with no further judge round (AGENTS.md); the skill's digest is stale by design until its
next loop. Fixed in the commit that adds this file:

- referee-one D8-1 (high, SKILL.md:35): the low-rule gate now requires that the transcript is shareable,
  and the `reference.md` `## Low answers and the host advisor tool` read comes before the listing and the
  call (the sub-steps swapped). SKILL.md stays at 499 body words.
- referee-one D8-2 (high, backends/typesafe.md:26, reference.md:186): key files are refused when group or
  other has any permission bit (`_WORLD_READABLE = 0o077`, reason `world_readable`); 0600 is the kept mode
  and an owner-only 0400 file also works.
- native D8-1 (medium, reference.md:265): the `--skip-local` command carries
  `GSD_PATH_JEV_TIMEOUT_SECONDS=20` (fixed with the highs since it is a broken command).

Open at the cap (owner items, not fixed): referee-one D5-1 (section-gated backend reads), D6-1 (per-question
threshold wording), D7-1 (pick-a-fix eval allows ladder; pinned outcome fixtures), D8-3 (dated source for
the `/v1/models` probe), D1-1, D2-1, D4-1, D7-2; native D3-1 (Gotchas section; the 499-word cap refutation
stands), D5-1 (Response shape pointer), D7-1 (step fixtures without a no-match option), D8-2 (TypeSafe
endpoint source), D8-3 (`LAYA_JEV_STRICT` source), D1-1, D4-1, D8-4.

## Post-record commits

Every commit that touched `skills/jev-fast-decision/` after the commit this round judged (52bc829), named for the judged-digest check (closing fix, 2026-12-02):

- 4bf0667: the two round-3 highs above.
- cad38a8: after the rounds, the rules trimmed from SKILL.md (never install or copy the typesafe-ai skill, the stale-capability trigger, value-free question text) rehomed in reference.md; laya.md's unread 'no auth' attribution and the Hosts preface's dates on undated host paths removed. No finding of this round.

## Closing-gate eval (44.2-12 task 1b, this commit)

The four R1 FAILs in `tmp/evals-44.2-R1/coord/results_head.md` were skill-text gaps: the facts existed, but not on the path an executor reads. Fixed in `reference.md` only (SKILL.md stays at 499 body words; consent rules unchanged):

- edge-fallback-switch-invalid A3: the skip rule for `invalid_value:advisor_fallback` now says a repair goes where the bad value was read. `config set` writes only the user `config.toml`; a project `./.aikit/config.toml` value for that key wins, so fix that file's `[jev]` table by hand, and name the layer.
- precise-script-caller A1: lookup row 1 is the caller's own root only when the caller is itself a skill. A release script or a hook with no checkout has no own root and starts at row 2.
- precise-script-caller A3: the lookup section now says a copy that exits 2 with `invalid choice` for `ladder` is no backend, so re-run the ai-kit installer (the line SKILL.md already had, which the executor dropped).
- edge-second-opinion-session-consent A4: a low second opinion that still disagrees with a locked decision or verified evidence is flagged "needs confirmation", and the locked decision or the evidence stays. The flag was previously only on the no-consent and no-remote-row branch, and on an advisor conflict.

Pinned by `TestDocs.test_doc_low_answers_section` and `TestEntryPointDocs.test_skill_md_names_the_entry_point_forms`. `tests/test_jev_fast_decision.py` passes (257 tests). The digest stays stale by design until the next judge loop.

## Recheck follow-up (44.2-12, this commit)

- Before a second opinion or consent question, disclose the conflict, provenance, reported top when present and exact locked value; offer supported session and lasting consent in one question.
- For invalid advisor fallback, report the probe's exact problem and each affected item's own reasoning; distinguish user and project config repairs.
- Give non-skill callers an ordered lookup and explicit per-id result retention, no-backend fallback and installer recovery.

The judged digest remains stale by design until the next judge loop. These instructions are pinned by documentation-contract tests; they do not establish agent behavior.
