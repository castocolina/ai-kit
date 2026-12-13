# Worked example: one HIGH finding, one narrow edit

An illustration from a reviewed project that has a `commit-work` skill (not a file of this repository); the reviewed document is that project's `docs/design.md`.

Finding from the report, in the reviewer's shape (the severity comes from the heading above it):
```
### HIGH
- **Context section omits fallback behavior** — Location: `## Context`, paragraph 2. Required: State that `commit-work` waits for explicit user authorization before running `git commit`. Why: the current text implies it commits automatically.
```

Edit made: in `## Context`, paragraph 2, changed "the skill commits automatically" to "the skill waits for explicit user authorization before running `git commit`" — only the behavior the finding names, confirmed by reading that project's `commit-work` SKILL.md under the codebase root (SKILL.md, Before editing step 3); nothing else is added.

Read-back (SKILL.md, After editing step 5): paragraph 2 now states the authorization wait, and no other line of the document differs from the step-1 read.

Resulting summary line:
```
- **Context section omits fallback behavior** — Severity: HIGH. Status: addressed. Edit: Rewrote Context paragraph 2 to state that commit-work waits for explicit user authorization before committing. Section: docs/design.md, ## Context, paragraph 2.
```
