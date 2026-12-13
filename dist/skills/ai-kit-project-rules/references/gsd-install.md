# GSD install

Read this before installing the fold's GSD capability into a project. Below, `gsd-tools` means
`node .claude/gsd-core/bin/gsd-tools.cjs` run from the project root. After these two steps,
[GSD install](fold.md#gsd-install) hands the unit brief to GSD's agents.

Before the first call, explain that even without `--yes` GSD runs crash recovery, which can
modify project capability state, delete stale ledger entries and revoke existing project capability
authorization. Ask the owner for permission to run this recovery-capable call; if permission is not
granted, stop. This permission is not approval to install executable code.

1. `gsd-tools capability install <this skill>/gsd/ai-kit-commit-fold --scope project`.
   The path must start with `./`, `../` or `/`: gsd-tools reads a bare relative path as a registry
   name and refuses it. Without `--yes`, the executable capability is not installed: GSD prints
   `"status": "aborted"` and what the capability adds (a command module the GSD CLI loads), then
   exits 1. Show that to the owner and ask. A request to install, even one that says to run it for real, is not that
   yes: the yes comes after the owner has seen the disclosure.
2. After a yes, run the same command with `--yes`. Treat `.gsd/capabilities/ai-kit-commit-fold/` and
   `.gsd-capabilities.json` as the repository's ignore rules say: where they are ignored (ai-kit
   keeps both local), never force-add them, and each fresh clone repeats `--yes` after the owner
   approves. Never use `--scope global`, and never leave `--scope` out (it defaults to global):
   a user-level install loads the module into every GSD project on the machine.

## Evidence

- The locally installed `bin/lib/capability-command-router.cjs` runs `capRunReconcile` before
  passing `--yes` to the installer; `bin/lib/capability-lifecycle.cjs` can delete stale ledger entries
  and revoke project capability authorization during recovery (inspected 2026-12-13).
- `capability install` without `--yes` on gsd-core 1.22.0 (`bin/lib/capability-command-router.cjs`,
  read 2026-12-01, the same file upstream:
  https://github.com/open-gsd/gsd-core/blob/v1.22.0/gsd-core/bin/lib/capability-command-router.cjs): an executable capability prints `status: aborted` and its disclosure, exits 1,
  and asks for a re-run with `--yes`; `--scope` defaults to `global`.
