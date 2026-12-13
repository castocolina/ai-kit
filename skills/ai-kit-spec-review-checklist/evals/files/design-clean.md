# Add a `--scope` override to the commit-message skill

## Context

The existing `commit-message` skill (its text is in `commit-message-skill.md`) reads the staged
diff with `git diff --staged`, writes one Conventional Commits message and prints it. It never
stages files, and it runs `git commit` only after the user's explicit authorization; until then
it waits. With nothing staged it stops with "nothing to commit".

Users of a monorepo want the message's scope to name the package they are working in, even when
the diff alone does not make that clear.

## Goal

Running the skill with `--scope <name>` prints a message whose scope is exactly `<name>`. Without
the flag the output is unchanged.

## Approach

Extend the existing skill; reuse its diff reading, message writing and printing as they are.
Add one step between writing and printing: when `--scope` is present, replace the scope part of
the message's first line with `<name>`.

## Components

| Component | Responsibility |
|---|---|
| Argument check (new) | Reads `--scope <name>` and rejects an empty name |
| Message writer (existing) | Unchanged: writes the Conventional Commits message |
| Scope override (new) | Rewrites the scope of the first line when a name was given |
| Printer (existing) | Unchanged: prints the message and waits, as today |

## Data flow

```
git diff --staged → message writer → message → scope override (only with --scope) → printer
```

Only the message text crosses each boundary.

## Error handling

- `--scope` with an empty or missing name: stop before reading the diff with
  "--scope needs a name"; nothing is printed.
- Nothing staged: the existing "nothing to commit" stop, unchanged.
- A first line that already carries a scope: the override replaces it; without one, it inserts
  `(<name>)` after the type. The subject is untouched, so the existing 72-character subject
  limit still holds.

## Testing

- With `--scope api` on a staged change: the first line reads `<type>(api): <subject>`.
- With `--scope` and no name: the run stops with "--scope needs a name" and prints no message.
- Without the flag: the scope override is skipped, so the first line keeps the scope (or no
  scope) the message writer produced.
- In every case, before any authorization, `git status` is unchanged: the run stages nothing
  and commits nothing.

## Out of scope

- Guessing the scope from the changed paths.
- Changing the type or the subject.
