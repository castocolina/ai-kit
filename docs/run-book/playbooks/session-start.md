<!-- ai-kit:playbook sha256=755cad82fa7fec59baad162ac06868e584fafaa4cb1d959d370960e1870d64c1 -->
# Session start

Do this at the start of a coding session, before the first edit. Do not repeat
a prior close: no close tests, no rehearsal, no push.

1. Resolve the repository root with `git rev-parse --show-toplevel`. Do not
   assume the shell's working directory.
2. Read the project's `AGENTS.md`, then
   [the playbook index](index.md) for the event you are about to handle.
3. Trust the previous close. Do not re-run its tests, installer rehearsal or
   verification. Consent for a later close or push stays where that procedure
   puts it.
4. If this checkout is a new linked worktree, follow
   [worktree-created.md](worktree-created.md) once. A second start in the same
   worktree skips that procedure.
5. For milestone work, read `.planning/PROJECT.md`, `.planning/STATE.md`,
   `.planning/ROADMAP.md` and the active phase `NN-CONTEXT.md` before planning
   or editing. A missing planning file is reported, not invented.
6. Confirm the tools you will call exist (`git`, `make`, and `gsd-tools` only
   when `.planning/config.json` exists). A missing tool is one line naming the
   install step. Do not install GSD.
7. Take the start-of-unit resource snapshot described in
   [end-of-unit.md](end-of-unit.md) before the first command that can create a
   process, container, browser, lock or temp file. Keep that snapshot for the
   close. Do not clean anything at start.

Stop when the root cannot be resolved or a required instruction file is
unreadable. Ask before reading host config or any credential file. Synthetic
fixtures stand in for both.
