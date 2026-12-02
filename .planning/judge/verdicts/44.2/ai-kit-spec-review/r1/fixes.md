# Loop 44.2 round 1 fixes: ai-kit-spec-review

Round 1 (judged at 93fd7ea): referee-one B 89.6 (0 critical, 5 high, 3 medium, 1 low), native Opus high
A 90.4 (0 critical, 0 high, 5 medium, 6 low). Not both A (D-11), so every finding is fixed or refuted and
round 2 runs.

referee-one:
- D8-4 (high, `ai_kit_spec/review_reports.py:93`): a cross-lane match at the same severity and Location
  keeps the other lane's differing title and Required text as an `  - Also from <key>:` sub-line (never
  parsed as its own finding); tests `test_a_merged_match_keeps_the_other_reviewers_correction`,
  `test_an_identical_match_adds_no_also_line`; lane-failure.md Commands says so.
- D6-1 (high): the native-skill revise template writes only the named paths, no commit or branch, and names
  a skipped step; wider scope needs the owner's yes (superpowers 7.0.2 `brainstorming` commits its design).
- D8-1 (high): a pathless request may glob candidates read-only and reaches the stage-gap guard.
- D8-2 (high): after setup only `active` continues (cross-ai-dispatch.md point 3).
- D8-3 (high): a GSD `{phase_id}` keeps its decimal part (`44.2`), confirmed in ROADMAP.md.
- D8-5: `<CODEBASE_ROOT>` quoted in every reference snippet (the pinned SKILL.md block line is unchanged).
- D5-1: Step 1 point 5 compacted to one paragraph; the command block is pinned (refutation plant 1).
- D7-1: the config-active eval simulates its tool answers and asserts the review-primary dispatch.
- D1-1: activation cues left the Your Task opening.

native:
- D3-1: one NEVER row for a rewrite past the named documents and a hand-written REVIEWS.md.
- D5-1: hard-tier wait, validator blocked, native revise handed off and no-fixer rows moved to
  references/surface-messages.md; pointers updated in SKILL.md and apply-findings.md.
- D6-1: a learned profile is re-read (SCHEMA.md required keys, a matching doc_types glob) before use.
- D7-1: the ambiguous-framework eval asks at most once.
- D8-1: Evidence gives the sub-agents page URL and the live schema check for other hosts.
- D1-1 (pair rule pinned, plant 2) and D8-3 (shared no-config block pinned, plant 3) refuted
  (tmp/judge-44.2/refutations-ai-kit-spec-review.md); `dispatch-execute` left the capability paragraph.
- D2-1: a binding question opens Step 1.5. D4-1: Not for names writing a spec or plan and brainstorming.
  D5-2: the sibling quota-policy link is gated. D8-2: no run folder, nothing to clean.

SKILL.md body words 6458 -> 6405.
