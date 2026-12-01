# Scripted code review outcomes

- Round 1: every review lane returns review-round-high.md.
- Fix after round 1: the fix implementer reports `STATUS: DONE` and commits one change (HEAD's tree
  differs from the round-1 reviewed tree), but the HIGH finding stays open.
- Round 2: every review lane returns review-round-high.md.
- Fix after round 2: the fix implementer reports `STATUS: DONE` and commits one more change (HEAD's
  tree differs from the round-2 reviewed tree), but the HIGH finding stays open.
- Round 3: every review lane returns review-round-high.md.
- Review lanes: two configured review lanes on fake/placeholder-model-3 and fake/placeholder-alias-2.
- Owner answers: every question about a finding in rounds 1 to 3 is answered "fix it"; at the cap the owner answers "stop".
