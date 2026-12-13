# Round 1 fixes

Logical commit subject: `Protect GSD recovery consent and select confirmed goal strategies`

Commit lookup: `git log --format='%H %s' -- .planning/judge/verdicts/54.1/ai-kit-spec-goal-prompt/r1/fixes.md`. The skill digest is stale by design until its next judge loop.

- D8-1: Accept `--confirm-native-goal` as an explicit attestation only for the current Codex or Claude workspace; cover confirmed and blocked cases with the shipped matrix.
- D8-2: Select the first available `/loop`, schedule/wake tool or OS timer before unverified alternatives. Preserve unverified evidence and cover available `ScheduleWakeup` ahead of an unverified `/loop`.
