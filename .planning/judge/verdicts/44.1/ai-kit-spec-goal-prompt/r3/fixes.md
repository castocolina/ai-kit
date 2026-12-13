# Loop 44.1 round 3 fixes: ai-kit-spec-goal-prompt

Two high findings (referee-one; referee-three had none), fixed under the 3-or-fewer rule; round 3 was the last
round, so no further round.

- D8-3 (high, SKILL.md:211): the "When something is missing" row now says no e2e command was detected and the
  first task looks for an existing suite that launches the real app and reuses it, creating one only if none
  exists; the same reuse-or-create wording replaces the create-only text of the "Create-first rule" in
  `references/e2e-and-evidence.md`. Files: SKILL.md, `references/e2e-and-evidence.md`.
- D8-4 (high, SKILL.md:199): the evidence line no longer says opencode, pi and cursor have no goal, loop or
  schedule primitive; it scopes the result to the recorded `--help` probes of the binaries checked, says detect's
  matrix lacks such a row for them, and that a scheduling tool the host lists is current evidence. No dated web
  citation is added (shipped text holds no dates). File: SKILL.md.
