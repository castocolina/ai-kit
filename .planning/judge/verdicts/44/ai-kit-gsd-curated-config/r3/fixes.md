# Loop 44 round 3 fixes: ai-kit-gsd-curated-config

Bar met before the fix (lowest 84.0, grade B, against the loop 43 base 84.8); 2 high findings, fixed under the 3-or-fewer rule. Round 3 is the last round of loop 44: no further round. The skill's digest is stale by design until its next loop.

- D8-2 (referee-one, high, SKILL.md:226): checking a new config's predicted removals after apply notifies the user only after the write. Step 4 now says no dry run confirms them and offers to create the config first (reworded within the same line); `references/writes.md` "Removals on a new config" runs `ensure-project` (only `config-new-project`) as its own approved write, then inventory, recommend, the replayed edits and a new dry run whose `remove` rows are read from the created config; the after-apply comparison stays only for a user who declines. Files: `skills/ai-kit-gsd-curated-config/SKILL.md` (Step 4), `skills/ai-kit-gsd-curated-config/references/writes.md`.
- D8-3 (referee-one, high, references/docs-and-cascade.md:18): "https only, with a 15-second timeout" overstated the fetch: the https check covers the starting URL (redirects are followed unchecked) and the timeout is per socket operation. The sentence now says exactly that. File: `skills/ai-kit-gsd-curated-config/references/docs-and-cascade.md`.

Pins: `tests/test_curated_config_flow_text.py` `test_exec_question_and_new_config_removals` (updated) and `test_reference_states_the_fetch_limits_as_coded`.

SKILL.md: 484 lines, 5507 body words before; 484 lines, 5507 body words after.
