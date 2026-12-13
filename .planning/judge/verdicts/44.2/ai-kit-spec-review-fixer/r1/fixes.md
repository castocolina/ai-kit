# Loop 44.2 round 1 fixes: ai-kit-spec-review-fixer

Round 1 had both judges at A (referee-one A 92.0 with 2 high; referee-three A 90.4 with 0 high), so the
loop ends here (owner D-11). The two highs (3 or fewer) are fixed with no further round; the skill's
digest is stale by design until its next loop. SKILL.md body stays at 1945 words.

referee-one:
- D8-1 (high, SKILL.md:69): restoring from the step-1 read could undo an earlier finding's edit in the
  same paragraph. After editing step 6 now copies each location just before a finding first writes it
  and restores only those copies (never the step-1 text); references/unusual-inputs.md's unrestorable
  write row names those copies. Files: SKILL.md, references/unusual-inputs.md.
- D8-2 (high, SKILL.md:104): with two report findings sharing a title, `jev_review._match` needs the
  Location on the summary line. The gotcha now says to add `Location: <its Location verbatim>.` after
  the Severity field for a shared title, and references/unusual-inputs.md escalates a re-pass name that
  matches several findings ("ambiguous title: name the Location") without editing any of them. Files:
  SKILL.md, references/unusual-inputs.md.

Paid for by removing two Common Mistakes rows that repeat the scope rule and the all-or-nothing rule
(referee-one D1-1, referee-three D1-1).

Open at the stop (medium and low, not fixed under D-11): referee-one D8-3 (an unusable report), D6-1
(sibling-text boundary), D5-1 (load the reference for every re-pass), D7-1 (byte-compare the casual
case); referee-three D2-1, D3-1, D4-1, D6-1, D7-1, D8-1, D8-2.

## Post-record commits

Every commit that touched `skills/ai-kit-spec-review-fixer/` after the commit this round judged (dd1947c), named for the judged-digest check (closing fix, 2026-12-02):

- f91f002: the two round-1 highs above.
- In this commit: the casual plan-findings eval allows escalation for missing design information,
  forbids invented behavior and retains the HIGH fix and conditional status checks. The digest is
  stale by design until the next loop.
