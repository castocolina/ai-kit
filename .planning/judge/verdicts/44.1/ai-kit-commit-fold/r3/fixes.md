# Loop 44.1 round 3 fixes: ai-kit-commit-fold

Three high findings (referee-one; referee-three had none), fixed under the 3-or-fewer rule; round 3 was the last
round, so no further round.

- D8-1 (high, SKILL.md:220): the numbered pre-execute step now runs `guard` and then requires
  `git branch --show-current` to name the unit's recorded branch; any refusal or a different branch stops.
  File: `skills/ai-kit-commit-fold/SKILL.md`.
- D8-2 (high, SKILL.md:81): with no PR on a GitHub remote the agent now stops before `ready` and tells the owner
  that signing in does not retry PR creation (an unchanged checkpoint stops at `nothing to push` before the PR step,
  and `ready` would record the unit with `no PR to mark ready`). File: `skills/ai-kit-commit-fold/SKILL.md`.
- D8-3 (high, references/unit-contract.md:126): the `ready --unit FILE` signal now says it checks no verification:
  the adapter confirms verification passed first, and `not_verified` comes only from a selector that reads a
  verification result, never from `--unit` (the reference stays system-neutral, per tests/test_flow_docs.py).
  File: `skills/ai-kit-commit-fold/references/unit-contract.md`.
