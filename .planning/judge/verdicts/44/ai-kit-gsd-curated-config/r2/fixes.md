# Loop 44 round 2 fixes: ai-kit-gsd-curated-config

Bar met before the fix (lowest 84.0, grade B, against the loop 43 base 84.8); 3 high findings, fixed under the 3-or-fewer rule with no further round. The skill's digest is stale by design until its next loop.

- D6-1 (referee-one, high, SKILL.md:139): the Step 3 execution yes/no did not say what a yes allows. The question now says a yes runs every exec target with full permissions, and the Step 4 approval repeats it while execution is on; `references/writes.md` (Cross-AI execution) gives the detail, including the active runner that keeps its behaviour while the render goes to `.new`. Files: `skills/ai-kit-gsd-curated-config/SKILL.md` (Steps 3 and 4), `skills/ai-kit-gsd-curated-config/references/writes.md`.
- D8-1 (referee-one, high, SKILL.md:75): a Step 0 decline left Step 1's `inventory` (catalog services, cache writes, the jev TCP check) running. The Step 0 question now names what `inventory` reaches and a no or no answer skips it; Step 1 does not run it after a Step 0 no or no answer until the user relaxes the limit; `references/docs-and-cascade.md` (Network consent) says so and gives the one-line notice for a request that was not asked. Files: `skills/ai-kit-gsd-curated-config/SKILL.md` (Steps 0 and 1), `skills/ai-kit-gsd-curated-config/references/docs-and-cascade.md`.
- D8-2 (referee-one, high, SKILL.md:225): the repeated dry run cannot confirm the predicted removals of a new config, and `apply` does not compare its removals with them. Step 4 now says so and points to the new `references/writes.md` section "Removals on a new config", which compares the apply report's `reconciled` keys with the approved predicted rows after apply and names any other removal as unapproved. Files: `skills/ai-kit-gsd-curated-config/SKILL.md` (Step 4), `skills/ai-kit-gsd-curated-config/references/writes.md`.

Pins: `tests/test_curated_config_flow_text.py` `test_consent_covers_the_inventory_reads` and `test_exec_question_and_new_config_removals`.

SKILL.md: 482 lines, 5449 body words before; 484 lines, 5499 body words after.
