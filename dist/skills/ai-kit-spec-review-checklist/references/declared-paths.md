# Declared paths are authoritative

Read this when a document declares concrete locations (worktree or target directories,
cross-repo references) and you are about to flag one (SKILL.md, *Codebase grounding*).

Treat declared locations as the source of truth for this review. A plan may deliberately place
a worktree outside the ambient convention (e.g. `../.worktrees/target-repo/<wt>` for a
cross-repo execution even though `CLAUDE.md`/`.claude/worktrees` say otherwise) — the user's
plan outranks the convention.

Flag a declared path only if it is:

- **internally inconsistent**: two paths for the same thing; or
- **against a hard constraint**: it collides with a tracked file, the constitution or the
  profile forbids it, or it lies outside every root the caller gave.

Never "correct" it toward the convention, and don't chase references across repos — ground each
claim against the specific root it belongs to.
