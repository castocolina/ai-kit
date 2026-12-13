# Loop 44 round 1 fixes: ai-kit-gsd-curated-config

Bar met before the fix (lowest 84.0, grade B, against the loop 43 base 84.8); 1 high finding, fixed under the 3-or-fewer rule with no further round. The skill's digest is stale by design until its next loop.

- D8-1 (referee-one, high, SKILL.md:385): `classify-skills` sends jev each unsorted skill's name and redacted description, which Step 0 did not name. Step 0's question now names that payload beside the changelog labels and the effort advice; the Skill roles bullet runs `classify-skills` only after Step 0's yes and, after a no, no answer, or an offline or no-write request, skips it and offers inventory's `unsorted` skills for sorting by hand (`classify-skills` has no `--offline`). Files: `skills/ai-kit-gsd-curated-config/SKILL.md` (Step 0, Skill roles), `skills/ai-kit-gsd-curated-config/references/docs-and-cascade.md` (Network consent), pinned by `tests/test_curated_config_flow_text.py` `test_consent_names_the_skill_sort_payload`.

SKILL.md: 480 lines, 5361 body words before; 480 lines, 5418 body words after.
