# End of task, plan or phase

Run at the end of a task, a plan, a phase or a spike. Helpers only read and
report. The operator rechecks an identity before removing anything.

## Gates, then fold

1. Do not run `make validate` before commit or push when the pre-commit and
   pre-push hooks run the same checks.
2. On a hook failure, fix the cause and rerun only that check's own target.
   Map the hook name to the target: `unittest` to `make test-unit`,
   `pyright` to `make pyright`, `vulture` to `make vulture`,
   `shellcheck` to `make shellcheck`, `ruff` to `make ruff`. The hook output
   names that target. Then commit again so the hooks rerun every check.
   Never substitute `make validate`.
3. Fold before any push of the unit branch. Follow the full policy in the
   installed skill's `references/folding-policy.md` (one commit per logical
   feature, never one squash per plan or phase, tree check before the swap,
   local backup tag deleted when the PR merges, `--force-with-lease` only on
   unmerged branches, primary remote only). Discover the skill directory; do
   not hardcode a machine path. The fold runs unattended and does not ask for
   confirmation.
4. A verification push of this unit's branch goes to the primary remote after
   that fold. Any other push, and every push to a secondary remote, needs the
   owner's consent. Do not push those yourself.

## Fresh evidence

5. Immediately before writing close text, re-read the verdict file and the
   summary file with `scripts/playbooks_close.py counts`. Compare each verdict
   label and every count with both current files and the close text. A missing
   file, an unreadable file, a different label or a different count is
   unresolved. Say `unknown`. Do not carry either forward from memory.

## Leftovers

6. Compare the close snapshot with the snapshot taken at
   [session start](session-start.md). For each of: process or process group,
   container, browser or Playwright, held lock, temp path (bytes and inodes),
   large scratch outside `tmp/`, swap pressure, and untracked non-ignored
   files, list identity, owner, and one proposed removal command.
7. Remove or move only a resource listed in the run's own ledger, written by
   the operator at start, whose close snapshot fingerprint matches the ledger
   (process start time, or file device and inode). Anything else is
   reported and left in place. A PID that appears in a diff or a log is not
   ownership.
8. Where the host forbids deleting outside `tmp/`, move the run's own `/tmp`
   leftovers into the repository `tmp/` instead of deleting them. Do not use
   a broad delete (`rm -rf /tmp`, `kill -9 -1`, an unscoped `docker rm`).
9. Run `scripts/playbooks_close.py untracked` and flag every untracked,
   non-ignored scratch file. An ephemeral file the run created is moved under `tmp/`, removed,
   ignored or committed before close. Untracked files that predate the unit
   are only reported.
10. Re-check the identity yourself before you run a removal command. The
    helper never runs it.

## Host-session verification

11. A check that needs a real host session is not owner-only. When `herdr` is
    installed, start the host (opencode or pi, as the check names) in a herdr
    pane, prompt it to run the check, read the result, and close the pane.
    Then mark the verification and acceptance lists from the fresh evidence
    and run the transition.
12. When `herdr` is absent, do not mark the item passed. Report the exact
    command the owner runs, for example:
    `herdr: unavailable; owner command: opencode run -- <check command>`.

Stop before close text when the fresh verdict or summary is missing. Stop
before a push when consent is required and has not been given.
