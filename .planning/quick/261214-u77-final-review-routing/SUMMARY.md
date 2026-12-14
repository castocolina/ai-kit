# Final-review routing evidence summary

On 2026-12-14, four independent native `gpt-6.2-sol` medium blind reviewers each received only their own names, descriptions and shuffled query file, assigned by group index modulo four. The `cd6168a` description-level test scored **398/400**; all 16 current sets were correct. The two false negatives were source queries #4 and #10 in the frozen `98d6d31` executor-superpowers set, both about completing a run after final review.

After the description in `skills/ai-kit-spec-execute/SKILL.md` was updated, a fifth fresh blind native `gpt-6.2-sol` medium reviewer scored **62/62** on shuffled successor and legacy executor queries, using unchanged labels. This was a focused retest, not a rerun of the full 400.

The appended 2026-12-14 entry in `.planning/phases/44.2-worked-skills-reach-grade-a/44.2-ROUTING.md` records source commits and paths, shuffle seeds, raw predictions per set, errors, and the retest description. Evidence: `tmp/u75/routing.py`, `routing.json`, `routing.log`, `retest.py`, and `second.json`. These are temporary artifacts and may not persist; reviewer independence and blinding are supplied provenance.

The blind follow-up exercised a legacy positive as well as successor queries; the trigger corpus remained unchanged. The focused test run before the judge comprised 302 tests. The fold replay identified a sibling-path issue: `end-of-unit.md` is at `skills/ai-kit-project-rules/assets/playbooks/end-of-unit.md`, not under `references/`; the related policy, adapter and helper are `skills/ai-kit-project-rules/references/folding-policy.md`, `skills/ai-kit-project-rules/references/adapter-guide.md` and `skills/ai-kit-project-rules/scripts/playbooks_close.py`.

The judge pass used one native `gpt-6.2-sol` medium reviewer only and scored **114/125 (91.2%, A)**. Its verdict is stale by design after follow-up changes, not a new gate. The three high corrections and whitespace-validation medium correction are applied; their details and the remaining suggestions are recorded in `.planning/judge/verdicts/54.12/ai-kit-spec-execute/r1/fixes.md`. Diff inspection confirmed the changes; post-judge test results await the integration report.

This is description-level routing evidence, not proof of live activation or phase closure.
