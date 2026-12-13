# Round 1 fixes

Logical commit subject: `Protect GSD recovery consent and select confirmed goal strategies`

Commit lookup: `git log --format='%H %s' -- .planning/judge/verdicts/54.1/ai-kit-project-rules/r1/fixes.md`. The skill digest is stale by design until its next judge loop.

- D8-1: Disclose that the first install call can reconcile legacy state, delete stale ledger entries and revoke project consent. Obtain separate approval before that call; retain the later approval for executable capability installation.
