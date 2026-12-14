# Review fixes

- D8-1: Delegate delta target existence and ordering to the resolved profile, and explicitly
  accept an already-synced OpenSpec REMOVED entry. Added a mirrored regression assertion.
- D7-1: Added one multi-document eval for explicit fused `+` input, comma-space output,
  finding locations, and the final raw status line. Existing eval cases are unchanged.
- The judge digest is stale by design until the next judge loop.
- Fix commit subject: `Protect earlier fixes and preserve actionable review evidence`.
