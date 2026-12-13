<!-- ai-kit:playbook sha256=5b8bda934f71c3c5dc8fe287344868adadfd2b8628d8aa3110f9b386d2c888fc -->
# Worktree created

Run once for a new linked worktree. A second start in the same worktree does
not run it again. Startup never closes, folds or pushes.

Phase 44.3's one-time initializer is planning-only in this tree, so this
procedure is the initializer: `make setup-dev`, then the existing Phase 30
index helper. Do not add a second indexer. The project's
`.pre-commit-config.yaml` already queues `fold.py index --detach` on
`post-checkout`; this hook does not repeat that command.

## When the hook runs

Git calls `post-checkout` as `hook <old> <new> <flag>`. Continue only when all
of these hold:

- `<old>` is forty zeros (a new checkout, not a branch switch).
- `<flag>` is `1` (a branch checkout, not a file checkout).
- `git rev-parse --absolute-git-dir` differs from
  `git rev-parse --path-format=absolute --git-common-dir` (a linked worktree,
  not the main checkout).

Any other invocation exits 0 and prints nothing. The hook never fails git.

## What the hook does

1. `cd` to `git rev-parse --show-toplevel`.
2. Run `make setup-dev`. On failure, print `setup-dev failed: <first line>` and
   continue. Do not retry inside the hook.
3. When `.planning/config.json` exists, probe project-local `gsd-tools` with
   `runtime-identity --raw`, bounded to 5 seconds, PATH and HOME only. Exit 0
   with a `packageName` string prints nothing. Any other result prints:
   `gsd-tools: project gsd-tools unavailable (<reason>); install step: make setup-dev`.
   Never install GSD, and never run a gsd-tools path read from project config.
4. Do not call `fold.py index` from this hook. Indexing stays on the Phase 30
   hook and on an explicit user invocation (`fold.py index` or
   `fold.py index --detach`).

## Opt-in install

`playbooks.py` only proposes `.git-hooks/post-checkout`. The parent applies a
proposal after the owner confirms it, and only when `original_sha256` still
matches.

- `core.hooksPath` must be unset, or already equal the common directory's
  `../.git-hooks` as a real directory. A symlink hooks path, a symlink
  `.git-hooks`, or a different hooks path is refused. The proposal then says
  to install by hand and names the exact hook path.
- An existing `.git-hooks/post-checkout` whose body digest matches the managed
  marker is owned and may be refreshed.
- Any other existing hook is not owned. Do not replace it. The check tells the
  operator to append the managed block, or to call the discovered hook path,
  quoted with `shlex.quote`, from their own hook.
- The managed hook records a stamp at
  `<git-common-dir>/ai-kit-playbooks/initialized`. A second checkout sees the
  stamp and skips setup.

Manual command when the proposal refuses the install:

```text
install .git-hooks/post-checkout from docs/run-book/playbooks, set
core.hooksPath to .git-hooks, then run: make setup-dev
```
