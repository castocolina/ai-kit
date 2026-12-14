# Judge round 1 fixes

- D8-1: Snapshot full relevant documents per finding, validate outcome and scope after read-back, and safely undo and verify all of that finding's changes before escalation. Stop with unresolved locations if recovery cannot preserve concurrent changes or be verified.
- D8-2: Distinguish summary matching by Location from the title-only mechanical re-pass, which still escalates ambiguous titles.
- Added focused contract regressions for ordering, scope, recovery, shared titles and grounding user-visible outcomes. Existing evaluation fixtures and test phrases remain unchanged.
- The historical rubric had a blind spot: it did not catch inventing an outcome from a label or request without a source statement. The safeguard requires grounding or deferral/escalation.
- The round's skill digest is stale by design until its next judge loop.
- Fix commit subject: `Protect earlier fixes and preserve actionable review evidence`.
