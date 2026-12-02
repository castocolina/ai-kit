# Loop 44.2 round 2 fixes: ai-kit-spec-review

Round 2 (judged at 79dbcc0): referee-one B 88.8 (0 critical, 3 high, 4 medium, 3 low), native Opus high
A 95.2 (0 critical, 0 high, 4 medium, 3 low). Not both A (D-11), so every finding is fixed and round 3
runs. Owner decision D-13 (received while round 2 ran): round 3's second judge is referee-three, not the
native seat.

referee-one:
- D8-1 (high): the Step 1.5 binding question asks for `.exit` files of subprocess lanes and report files
  of native lanes, and checks `Judged by:` only after a logged merge, against the round.
- D8-2 (high): apply-findings rule 1 applies only on an exact archetype match; no match falls through to
  the flat, fused-document and direct-edit rules.
- D6-1 (high): explicit review-only or no-edit language wins over `/ai-kit-spec-review`'s default and is
  saved as `revisions_authorized` for a resume.
- D8-3: the stage is computed within the requested phase or feature folder; repository-wide prerequisites
  count separately.
- D7-1: the generic RFC and ambiguous-framework evals simulate every response and assert the RFC changed.
- D5-1: the Step 1.5 merge block points at lane-failure.md Commands (the dispatch block stays pinned,
  refutation plant 1).
- D8-4: the hard-tier message says a sibling was merged only when one was; otherwise no report merged.
- D5-2: the routing snapshot is read only when the owner compares bundled routes. D4-1: a shorter
  description without the repeated trigger list. D1-1: the generic shell-syntax lesson dropped from
  point 5 (the truncated-roster lesson kept).

native:
- D1-1: one stage-gap message (Step 5's row); Step 0.6 point 4 points at it.
- D5-1: as referee-one D5-1. D5-2: the loop diagram is read only on request.
- D7-1: new eval `edge-review-only-asks-before-fix` (no fixer before the question, the no-edit message,
  the RFC byte-identical, the run folder kept).
- D8-1: `resolve-timeout-tiers` prints a line recorded as the literal `<TIMEOUT_TIERS>`, substituted in
  the dispatch and the resume argv.
- D8-2: the brainstorming "committed" fact names the installed superpowers 7.0.2 SKILL.md, read on
  2026-12-01, and says the installed copy decides.
- D8-3: the native `capability-block` paths are substituted as double-quoted arguments (the pinned
  command text is kept).

SKILL.md body words 6405 -> 6402 (the Step 0.5 intro trimmed to pay for the fixes).
