# The write target and the replacement gate (spec-config Step 2.1)

Read this at SKILL.md Step 2.1, before any reviewer question. The global file is the user layer, resolved once
to an absolute path and called `<user config>` below; read "Layers" in [`config-file.md`](config-file.md) for
its path rule and for when a file holds a roster.

## Pick the target

Take the first case that applies:

1. Step 1.5's pending-old-roster case already resolved, gated and announced the target: reuse it (ask
   nothing again) and go to "After the target" below.
2. Both `--local` and `--global`: they name no target; ask the owner which one is meant, then continue as
   case 3.
3. `--global` alone: `<user config>`; `--local` alone: `./.aikit/config.toml`. Either flag is an explicit
   choice, so skip the ask in case 4.
4. Neither flag (the common case): the default is **local** (`./.aikit/config.toml`), since a per-project
   config cannot silently affect other projects. `Read` `<user config>`: with no global roster there,
   proceed with the local default silently. With one, ask before writing anywhere: "A global roster already
   exists at `<user config>` (or as an old `review-spec.toml` there that migrates into it). Write a
   per-project roster at `./.aikit/config.toml` instead (recommended — doesn't touch the global roster), or
   replace the global roster?" — with the local option first/default. When that global roster is an old
   roster awaiting migration, offer replace in its two forms, "replace" and "replace, and keep the old
   roster as `review-spec.toml.migrated`". Either form is the replacement consent for the global file, and
   the keep form is also its keep answer.

## The replacement gate (every flag combination)

`Read` the resolved target itself. If it already holds a roster and the owner has not already approved
replacing that exact file above, ask: "`<resolved absolute path>` already holds a roster. Replace it with the
roster built in this run (its current lanes and policy are lost unless you re-enter them, with the comments
of any lane or policy table the new roster drops; other tables and their comments are kept; an old
`review-spec.toml` migrates first and is deleted once the migration's value check passes), or stop and keep
it?" — with "stop" first/default.

- An old roster awaiting migration beside a target with no `[lanes]` table adds a third answer, "replace,
  and keep the old roster as `review-spec.toml.migrated`", which also migrates first. Beside a target that has a
  `[lanes]` table, the old file is never migrated or removed (the table wins): say so and leave it for the
  owner to delete.
- `--local` and `--global` choose the target, never consent to replace it.
- On "stop", end the run without writing (roles confirmed at Step 1.6 are not written either).
- A "replace" answer covers the roster the owner saw, not the path: keep what the gate showed, and Step 3
  compares it again before writing (`write-roster.md`).
- Only an explicit "replace" (either form) lets Step 3 pass `--replace`, and only the keep form adds
  `--keep-backup`; without `--replace`, `render-toml --out` refuses an existing roster and writes nothing.

## After the target

Every case, case 1 included, ends here: SKILL.md Step 2.1 announces the target, then runs the
`confirm-skill-role` calls of the roles the owner confirmed at Step 1.6
([`skill-role-sorting.md`](skill-role-sorting.md)), then goes on to Step 2.2.
