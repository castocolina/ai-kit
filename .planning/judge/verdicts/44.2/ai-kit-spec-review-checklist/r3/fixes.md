# Loop 44.2 round 3 fixes: ai-kit-spec-review-checklist

Both judges graded round 3 A (referee-one 91.2, referee-three 91.2): the loop ends here (owner
D-11). Two critical, important or high findings across the pool (AGENTS.md: 3 or fewer are fixed
in the skill's own files; no further judge round). The skill's digest is stale by design until
its next loop. SKILL.md is unchanged by these fixes.

- opencode:router-env/my-referee-one D8-1 (high): `references/frameworks/openspec.md` now spells
  out every RENAMED branch of archive's merge: FROM and TO both present is a blocking collision
  ("target already exists"), both absent is "source not found", FROM absent with a case or
  spacing variant present is a typo'd header, and only FROM absent with TO present (after that
  near-miss check) is an already-synced no-op. Source: OpenSpec `src/core/specs-apply.ts` on
  `main`, checked 2026-12-02.
- opencode:router-env/my-referee-one D8-2 (high): `references/frameworks/kiro.md` names both
  documented workflows, Requirements-First and Design-First
  (https://kiro.dev/docs/specs/feature-specs/, checked 2026-12-02), uses `lifecycle_order` for
  prerequisite checks only when the caller says the spec is Requirements-First, and never reports
  an absent upstream document as a gap otherwise.

Pinned in `tests/test_ai_kit_spec_review_checklist.py` (`test_openspec_profile_knows_renamed_deltas`,
`test_kiro_profile_knows_both_workflows`). Fix commit: recorded in the plan 44.2-11 summary.

## Post-record commits

Every commit that touched `skills/ai-kit-spec-review-checklist/` after the commit this round judged (aa3b057), named for the judged-digest check (closing fix, 2026-12-02):

- 3e96923: D8-1 and D8-2 above (the fix commit the plan 44.2-11 summary names).
