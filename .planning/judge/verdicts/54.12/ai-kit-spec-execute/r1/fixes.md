# Judge follow-up: ai-kit-spec-execute

One native `gpt-6.2-sol` medium judge reviewed the earlier snapshot and scored it **114/125 (91.2%, A)**. Its verdict is stale by design after follow-up changes; it is not a new gate.

## Applied fixes

- **D5-2 — HIGH:** Linked the pre-checkpoint consent check directly to `../../ai-kit-project-rules/references/fold.md#push-consent`.
- **D5-3 — HIGH:** Linked both refusal guidance references in `references/fold-step.md` and `references/start-step.md` directly to `../../ai-kit-project-rules/references/fold.md#read-the-report`.
- **D8-1 — HIGH:** Aligned restored no-pin Step 2 and `references/state-management.md` with Step 3's first-matching order, preserving pinned and session-mode exceptions, Claude Code's native model bump and the anchored floor for ladder-escalation routes. Added a check of the restored-round dispatch guidance and table.
- **D8-2 — MEDIUM:** Rejected whitespace-only external CLI key, runtime and model before appending scalars while preserving permitted empty native session fields. Added malformed-input cases in `test_superpowers_reentry.py`.

Fix commit subject: `Clarify executor completion and validate restored execution lanes`.

The changes were verified by diff inspection; post-judge test results await the integration report.

## Open suggestions

- **D1-1 — LOW:** Consider removing the general shell-expansion explanation while keeping the scalar loader, no-pasted-JSON instruction and quoted argv forms.
- **D5-1 — MEDIUM:** Consider moving branch-specific fold outcomes and cleanup details to the fold reference, keeping the review gate, reference and config-check cross-link.
- **D7-1 — MEDIUM:** Consider pairing the standalone-fold negative with an active-run final-review positive. The trigger corpus remains unchanged; the blind follow-up exercised a legacy positive.

The focused suite ran 302 tests before the judge. No post-judge test result or new gate is asserted here.
