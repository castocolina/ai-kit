# Unit contract

Read this when a flow report ends `refused <reason>` with a reason the common tables in
[Read the report](fold.md#read-the-report) and [Unit flow](fold.md#unit-flow) do not list, when
writing a unit or checkpoint JSON file, or when reading the stack record.

The unit flow takes work from any planning system through one neutral contract. An adapter
(a planning system's own hook or script) writes the unit JSON, calls `start`, and sends the
flow its checkpoints and signals. The flow does not know which system produced them. The
adapters are in `adapter-guide.md`; the folding rules are in `folding-policy.md`.

## Terms

- **Unit**: one finished piece of planned work that gets one branch and one PR.
- **Checkpoint**: a point inside a unit where its work is folded into logical commits and
  pushed. A unit may have several checkpoints; its last one is marked `--final`.
- **Target branch**: a branch units merge into. Configured per project in the settings file;
  the default is the branch `refs/remotes/origin/HEAD` names (whatever the settings remote is;
  check with `git symbolic-ref refs/remotes/origin/HEAD`), else `main`.
- **Trunk**: the target branch a stack is based on.
- **Stacked unit**: a unit that branches off the newest unmerged unit below it, or off the
  trunk when none is unmerged.
- **Hotfix unit**: a unit that branches off its own target and never joins the stack.

## Unit JSON (`--unit FILE|-`)

Required keys:

- `schema`: the integer `1`.
- `id`: a string matching `^[A-Za-z0-9._-]{1,64}$`. It names the unit in the stack record,
  the report and the backup tags.
- `kind`: `stacked` or `hotfix`.
- `branch`: the unit's branch name.
- `title`: a non-empty string; the draft PR title.

Optional keys:

- `target`: the target branch. Defaults to the trunk.
- `goal`: a one-line description for the PR body.
- `mvp`: a boolean. Enables the MVP fast path (below).

An unknown key, a missing required key or a bad value refuses the call (`unknown_field`,
`missing_field`, `bad_value`) and changes nothing.

## Start and local planning commits

`start` creates the unit branch on the stack top and checks it out. With `--plan` or `--phase`
the adapter also names the unit's plan paths: for `--plan`, the plan file and the spec its
`**Spec:**` line names (when that file is in the repo); for `--phase`, the phase directory. When HEAD has commits that touch those paths and
that no remote branch and no recorded unit holds (a plan committed only locally), `start` keeps
them on the unit branch: the branch starts at HEAD when HEAD sits on the stack top with only
such plan commits between; otherwise only those plan commits are cherry-picked onto the stack
top, from a clean tree only (`dirty_tree` otherwise), so unrelated local commits stay off the
unit and out of its PR. A pick that fails is aborted, HEAD is restored, the
new branch is deleted and `start` refuses `plan_not_carried`, naming the commands for the
owner to run; the agent stops and shows them. The record keeps their count as `carried`; a plan-file checkpoint without
`--base` folds from above them, so the planning commits are never folded.

Without syncing, `start` of a new unit refuses and changes nothing in two cases: `stale_parent` when
the newest unmerged unit in the stack record has no local branch (the report names that unit and its
branch), and `unrecorded_head` when HEAD is a branch that is neither a recorded unit nor a target
branch and holds commits that no remote branch, no recorded unit and the stack top hold, other than
the plan commits `start` carries (the report lists up to ten as `<sha12> <subject>`, then how many
more). `no_trunk` means only that the target has no remote-tracking ref to stack on. `stale_parent`
is checked first; in a repository whose configured remote is missing, `no_remote` comes before
`unrecorded_head`. With a selector
that a planning tool resolves, that tool's own phase query runs before either refusal and may
rewrite the tool's own legacy config keys; that is the tool's behaviour: the refusal itself moves no
branch, edits no stack record and writes no config.

`start` on a recorded unit (a re-discuss) is safe to repeat:

- `open`: its deleted local branch is recreated at its recorded pending or pushed tip, then the
  unit is reused and checked out. With no recorded tip it refuses `branch_missing`;
  a branch that left its parent tip refuses `wrong_parent`.
- `finished` or `ready`: a deleted branch is recreated the same way and the unit
  is reused and checked out; when that fails (`branch_missing` or `wrong_parent`) the unit is only
  reported.
- `merged`: only reported.

A reported unit exits 0 and HEAD stays where it was. Start never syncs, fetches or catches up
pending pushes; reconciliation happens at checkpoint or another explicitly syncing command. It does
not run a boundary; brief preparation is deferred to the planning or first wave boundary.

## Boundary (`boundary`)

`fold.py boundary <selector> --point start|plan|wave`, or `boundary --next --point plan` before a
unit exists, prepares `.aikit/brief/SKILL.md` for the next agents without rebuilding indexes.
It reuses an intact brief when its identity matches: unit, branch, base branch, HEAD, previous unit,
previous branch and previous-unit range. Point and timestamp do not trigger a rewrite; index refresh
alone does not invalidate the brief. Recover missing or stale indexes when needed with `fold.py index`
or the asynchronous worktree queue. If a cached brief lists file names only, query the recovered index
or read source directly. The three explicit points are the unit's start, before planning, and before
the first execution wave; the `wave` point is skipped once every wave-1 plan
of the unit has its summary. Missing tools are reported without failing the boundary.
The report includes `brief:`, `outcome:`, and any missing-tool or `note:` lines; the
brief lists the previous unit's range and changed files, an explore instruction for the agents,
and the tracked documents that mention the changed names. The brief says which documents mention
a name, never what a document describes. A recorded unit whose branch is not HEAD is refused
(`ref_mismatch`) before any refresh or write.

## Checkpoint JSON (`--checkpoint FILE|-`)

Read this when writing a checkpoint file for `--checkpoint` or for `fold.py fold`. One JSON
object; unknown keys are ignored. `fold_engine.load_checkpoint` validates it, and a bad value
refuses `bad_checkpoint`. A checkpoint whose `ref` is not the unit's branch, or a HEAD that is not
on the unit's branch, refuses `ref_mismatch`. Both are checked after the sync and the push
catch-up, which may already have moved or pushed other units; the fold itself changes nothing.

- `schema`: the integer `1`.
- `unit`: the id (the pattern of the unit JSON `id`); it names the backup tag.
- `ref`: `refs/heads/<branch>`, the branch to fold.
- `base`: the full sha below the first commit to fold.
- `end`: the full sha of the last commit to fold; defaults to `tip`. Commits in `end..tip` are
  replayed unchanged on top of the folded ones.
- `tip`: the full sha of the branch tip that was tested.
- `base_branch`: the branch never rewritten (its local and `origin/` copies); the unit flow
  replaces it with the unit's target.
- `merged_refs`: optional full ref names whose commits are never rewritten.
- `own_merge_subjects`: optional subject prefixes of the merges that fold away; any other
  merge in the range refuses `foreign_merge`.
- `candidates`: the features, in order: each has `id`, `title`, `files` (paths) and an optional
  `summary`. Each commit joins the candidate whose files it touches most.
- `docs_paths`: optional path prefixes that go into the last folded commit.

```json
{"schema": 1, "unit": "unit-a", "ref": "refs/heads/demo/unit-a",
 "base": "<40-hex sha>", "tip": "<40-hex sha>", "base_branch": "main",
 "candidates": [{"id": "t1", "title": "Feature A", "files": ["a.py", "tests/test_a.py"]}],
 "docs_paths": ["docs/"]}
```

## Signals

The adapter sends three signals, in this order. Each maps to one command:

1. **Checkpoint reached**: `checkpoint --unit FILE --checkpoint FILE`. The flow folds the
   checkpoint's commits into logical commits and pushes the unit branch. A unit with no record
   is started first, under `start`'s rules, when HEAD is already on its branch; anywhere else the
   checkpoint refuses `not_started`.
   `--unit-id` always needs a recorded unit.
2. **Unit finished**: `checkpoint --unit FILE --checkpoint FILE --final`. The same fold and
   push as a checkpoint; the unit is marked `finished`.
3. **Verification passed**: follow the [Unit flow PR check](fold.md#unit-flow) before `ready --unit FILE`.
   A successful MVP target push needs remote-target verification and no ready; an expected GitHub
   draft with `pr: none` needs the documented PR recovery path. Otherwise the flow marks the draft PR
   ready for review. It refuses `signal_order` before `checkpoint --final` or while a unit below is
   not ready. It does not check verification for `--unit`: the adapter confirms verification
   passed before this call (`not_verified` comes only from a selector that reads a verification
   result, never from `--unit`).

What the flow does at each signal:

- Checkpoint: fold, then push the unit branch with its explicit refspec and lease. The first
  push of a unit opens a draft PR against its parent unit's branch while that parent is
  unmerged, else against the unit's target. A later push updates the branch.
- Unit finished: as a checkpoint, then the unit is complete and waits for verification.
- Verification passed: marks the draft PR ready. A PR is never marked ready before the unit
  is finished.
- MVP fast path (unit `mvp: true`, and no unmerged unit below it): each checkpoint
  fast-forwards the target to the unit tip and pushes the target. No PR is opened. An MVP unit
  above an unmerged unit is not refused: the report says `mvp_below_unmerged: ...; opening a draft
  PR instead` and the checkpoint pushes the unit branch. A pending MVP tip that the catch-up sends
  is pushed as the unit branch; the target moves at the unit's next checkpoint.
- A checkpoint with no new commits makes no push. When the fold rewrote the unit and the restack of
  the units above pushed it with
  them (one atomic push), the report says `pushed <branch> at <sha12> with the units above` and the
  outcome is `done`.

## Stack record and settings

- Stack record: `ai-kit-stack.json` in the git common directory. Schema `1`, with a `units`
  list in stack order. Each entry holds the unit's id, kind, target, branch, parent, the
  parent tip at start, the PR number, the state (`open`, `finished`, `ready`, `merged`), the
  `mvp` flag, the remote sha last pushed by the flow, any pending sha left by a skipped push,
  the backup tags of its folds, the title, the goal, the checkpoint count and `carried` (the
  local planning commits `start` kept below the fold range).
- All-units view: `fold.py show --all` prints one line per recorded unit in stack order,
  `unit <id> branch <branch> parent <parent> state <state> exists <yes|no> tip <sha12|none>`
  (`exists no` and `tip none` when the unit's local branch is gone), or `units: none` when no unit
  is recorded. It reads the record and the local branches only: no sync, no remote call, no write,
  no report header; it exits 0.
- Settings: `.aikit/flow.json` in the main worktree, ignored by git. Keys: `schema`, `repo`,
  push approval (`consent`), `granted`, `remote` (default `origin`), `targets` and `gates`. `gates` holds the
  project's own commands; each command is one argv list.

## Push consent

Before a guarded rewrite or push, the mutation guard checks affected recorded branches, including
branches moved indirectly by a restack. It refuses a recorded merged unit and detects some published
commits already on the locally known remote target when the local tip is ahead. A no-PR MVP unit is
exempt from those local checks. With push consent and a GitHub primary remote, it also checks each recorded
PR by number in that repository: the head branch must match, the PR must not be cross-repository,
and its state must be `OPEN`. A merged PR refuses `merged_branch_push`; an invalid identity, closed
or unverifiable PR refuses `pr_failed`. Units without a recorded PR get no PR lookup. This is a
mutation guard, not a startup probe: `start` and the read-only `guard` do not verify PR state.

Without push consent, no forge preflight runs; local checks use the record and locally known refs and
cannot establish whether a PR merged remotely. Non-GitHub remotes also get no PR lookup. A Git
branch lease protects against a remote ref changing, not a PR merging after the last observation:
there is no atomic guarantee across Git and the forge, even if the remote branch remains unchanged.
On refusal or a suspected race, stop and preserve local commits and refs; inspect local and remote
tips and the PR read-only, then ask the owner how to recover. Do not force-push, delete the branch,
edit the record, or infer an ambiguous merge from local tip ancestry alone.

- Pushes and PRs need push consent, granted once per repository: `fold.py consent grant`
  (`--add-exclude` also adds `.aikit/` to `.git/info/exclude`, so git ignores the settings
  file). `fold.py consent revoke` removes it; `fold.py consent status` reads it.
- Without push consent a checkpoint still folds the branch locally and the report lists
  `skipped: <unit> push <branch>` and `outcome: <unit> skipped (no consent)`. The folded sha
  is kept as the unit's pending sha.
- `fold.py consent grant` pushes nothing itself. The next `checkpoint` or `ready`
  catch-up pushes the skipped tips in stack order, bottom up; an upper unit stays pending
  (`kept <ids> pending: ...`) while a unit below it is not pushed at its local tip.
- Without push consent `ready` reports `skipped: <unit> ready` and leaves the unit `finished`,
  `merge-chain` refuses `no_consent`, and no sync fetches the remote.

## Hotfix and merge chain

- Hotfix targets come from the settings (`fold.py settings show`). `fold.py hotfix --target BRANCH
  --name SLUG` creates branch `hotfix/<SLUG>` with unit id `<SLUG>` off the target. A phase or
  plan started while HEAD is on that branch joins it (`joins hotfix unit <id>`) and records no unit
  of its own. Push the hotfix with `fold.py checkpoint --unit-id <SLUG> --checkpoint FILE` on its
  branch; pass `--final` on the last checkpoint (the `--unit-id` selector gives no finish signal),
  then, once its verification has passed, `fold.py ready --unit-id <SLUG>`.
- `fold.py merge-chain` (or `--unit-id <hotfix id>` for one hotfix) merges PRs. Run it only when the
  owner asks. Its report lists `merged: <unit> (#<pr>)` per merged unit and, when it stops early,
  `stopped at <unit>: <reason>`; its outcome line says `done` either way, so report those lines.
  After each merge it deletes the unit's remote branch, its local branch when the target holds it
  and no other worktree has it checked out (`kept local <branch>: ...` names that case), and the
  backup tags the flow recorded, then fast-forwards the local target. Tags of a standalone fold,
  or of earlier plans in a multi-plan checkpoint, are not recorded: list `ai-kit-fold/<unit>/*`
  tags and ask the owner before deleting any.
- `--until` caps the merges, not the checks. Before anything merges, the chain checks every
  unmerged stacked unit, those above the cutoff included: each needs a PR (`no_pr`) whose base is
  its parent unit's branch, or the target for the bottom one (`base_mismatch`). So an upper unit
  with no PR stops a chain `--until` a lower unit before any merge: for a stack phase-06, phase-07,
  phase-08 where phase-08 has no PR, `merge-chain --until phase-07` refuses `no_pr` and merges
  nothing. It then merges in stack order up to and including the `--until` unit; after each merge
  the next unit's PR, the first one above the cutoff included, is retargeted to the target. A
  `stopped at <unit>: <reason>` line (`draft`, `check pending`, `check failing`,
  `mergeability pending`, `conflict`, `merge not confirmed`) ends it early.

## Restack

`restack` and every command that syncs first (`checkpoint`, `ready` and `hotfix`) reconcile
the stack. With push consent they fetch and mark the units merged on the remote. First, when a
unit's parent branch has moved past the parent tip recorded for that unit (a plain commit on a lower
unit, or a lower unit folded or amended over its pushed tip), that unit and every unit above it are
rebased onto the parent's new tip, the highest moved unit first, until each recorded parent tip
equals its parent's tip. When the restack has no conflict, every unit's own commits are kept, also
one whose change the new lower tip already holds (it stays as an empty commit); a conflict resolved
to the lower side drops the commit it empties (the owner's resolution). Before that pass, every open
unit's branch must exist and hold its recorded parent tip; otherwise the command refuses
`branch_missing` (the branch is gone) or `wrong_parent` and moves nothing. Then, when the remote
target has commits the bottom unit lacks, the stack is rebased onto it. When a lower unit was
restacked, the sync pushes nothing, the rebase onto the target included, also after
`restack --continue`, so a plain `restack` pushes nothing: the new tip of each unit that has a
pushed or pending sha is kept as pending, and a unit with neither stays unpushed (a restack never
makes a unit's first push; that stays with the unit's own checkpoint). The next push under
push consent (a checkpoint or ready catch-up) sends a pending
tip; the catch-up sends it only when every open stacked unit below it is pushed at its local tip, and
until then keeps it pending with one report line, so it never publishes a lower unit's unfolded or
unpushed commits under an upper unit's branch. When no lower unit moved, the rebase onto the target
is pushed under push consent as before. A conflict pauses as any restack does (`restack --continue`
or `restack --abort`); until then every syncing command refuses `restack_pending`. The command saves
every branch tip and the stack record once, before its first rebase: `restack --abort`, or any stop
that restores, puts every branch and the stack record back as they were when the command started,
also when a later step paused or refused (for example a branch checked out in another worktree)
after an earlier step had already moved branches; a refusal before anything moved leaves nothing to
abort. `restack --continue` finishes the paused step, and the next `restack` (or syncing command)
restacks any unit still left behind. `guard`, `show`, `boundary` and `merge-chain` never sync.

## Report

Plain text. The unit commands, `hotfix`, `restack` and `merge-chain` print a first line
`flow <command> <unit>: <branch>` (`restack` and `merge-chain` use `-` for both) and a last line
`outcome: <unit> <done | nothing to do | skipped (no consent) | paused | aborted | refused
<reason>>`; `fold.py consent grant`, `fold.py consent revoke` and `settings set` end with their
own outcome words. The lines between depend on the command (one `skipped:` line per skipped
push, one `caught up` line per pending unit, one `merged:` line per merged unit). Other forms:

- a selector that does not parse or resolve: one line, `flow <command>: refused: <reason>:
  <detail>`;
- `show <selector>`: `state:` and `pr:`; `show --all`: unit lines or `units: none`;
- `settings show`: `remote:`, `targets:`, `gates:`; `fold.py consent status`: one line;
- a command missing from this install: a line on stderr, exit 2.

Redaction: PR text read back from `gh`, merge-chain forge messages and the commit subjects of an
`unrecorded_head` refusal are redacted; git's own error lines (`git_error`, `push_failed`) are
printed as git wrote them.

## Reason codes (refused)

`missing_field`, `unknown_field`, `bad_value`, `signal_order`, `not_verified`, `wrong_parent`,
`no_trunk`, `no_remote`, `settings_not_ignored`, `target_branch_push`, `merged_branch_push`,
`stale_lease`, `push_failed`, `not_descendant`, `dirty_tree`, `not_started`, `ref_mismatch`,
`branch_missing`, `mvp_diverged`, `mvp_target_checked_out`, `no_gates`,
`restack_pending`, `bad_resolution`, `gate_failed`, `unknown_target`, `chain_locked`,
`base_mismatch`, `branch_in_worktree`, `unrecorded_branch`, `not_hotfix`, `bad_checkpoint`,
`plan_not_carried`, `no_consent`, `no_pr`, `pr_failed`, `rebase_conflict`, `restack_not_paused`,
`stale_parent`, `unrecorded_head`,
and every fold refusal reason, passed through unchanged. A sync that pauses on a rebase conflict
also ends `refused conflict` (below).

## Next step by reason

The tables in [Read the report](fold.md#read-the-report) and [Unit flow](fold.md#unit-flow) cover the common reasons; this table covers every one:

| Reason | Meaning and next step |
|--------|-----------------------|
| `missing_field`, `unknown_field`, `bad_value`, `bad_checkpoint` | A unit or checkpoint input, or a flag, is wrong. Fix the input. |
| `not_started` | The unit is not recorded. Run `fold.py start` with the same selector, then re-run. |
| `ref_mismatch` | HEAD, or the checkpoint's `ref`, is not the unit branch. Switch to it or fix the file. |
| `branch_missing` | An open unit's branch is gone. With a pushed or pending tip in the record, `fold.py start --unit-id <that unit>` recreates it (owner's go-ahead); with none, show the owner. |
| `wrong_parent` | A unit branch no longer holds its recorded parent tip. Show the owner. |
| `signal_order`, `not_verified` | The unit is not finished (`checkpoint --final`) or a lower unit is not ready; or the verification the selector reads has not passed (wait for it). |
| `no_remote` | The settings remote is not configured. Ask which remote (`fold.py settings set --remote NAME`), or work on without the flow. |
| `no_trunk` | The target has no remote-tracking ref. `git fetch` the remote, then re-run. |
| `settings_not_ignored` | `.aikit/flow.json` is not ignored. Ask the owner: `fold.py consent grant --add-exclude`, or `.aikit/` in `.gitignore`. |
| `unrecorded_branch` | A local branch outside the record sits in the range a restack would move. Show the owner. |
| `conflict` | A sync paused on a rebase conflict. Resolve as [fold procedures, Cascade conflicts](fold.md#cascade-conflicts), then re-run the command. |
| `rebase_conflict` | A rebase failed in a way that is not a resolvable conflict; every branch was restored. Report it. |
| `restack_pending`, `restack_not_paused` | Run `fold.py restack --continue` or `--abort` first; or there is no paused restack to continue. |
| `bad_resolution`, `gate_failed`, `no_gates` | See [fold procedures, Cascade conflicts](fold.md#cascade-conflicts). |
| `stale_lease` | The remote branch moved since the flow's push. Show the owner; never force. |
| `not_descendant` | The unit tip no longer holds its pushed tip, so the push would rewind the remote. Show the owner. |
| `target_branch_push` | The push guard refused to rewrite a target. Report it as a bug. |
| `merged_branch_push` | The mutation guard found a merged or potentially published unit. Stop, preserve local commits and inspect the tips and PR read-only with the owner; do not force or clean up an ambiguous merge. |
| `push_failed` | git push failed (its last stderr line follows); for MVP, `local <target> is ahead`. Report it. |
| `mvp_diverged`, `mvp_target_checked_out` | The MVP target cannot fast-forward (missing, diverged, or checked out elsewhere). Show the owner. |
| `unknown_target` | `hotfix --target` names a branch not in the targets setting. Ask the owner. |
| `no_pr`, `pr_failed`, `base_mismatch`, `not_hotfix` | Merge-chain or `ready`: a unit has no PR, `gh` failed, a hotfix PR has another base, or the id is stacked. Show the owner. |
| `chain_locked`, `no_consent` | Another merge chain runs (wait); push consent is missing (ask the owner). |
| `branch_in_worktree` | Another worktree holds that branch. Ask the owner to switch it away. |
| `dirty_tree` | Tracked files have uncommitted changes. Ask the owner to commit or discard them, then re-run. |
| `plan_not_carried`, `stale_parent`, `unrecorded_head` | See [fold procedures, Unit flow](fold.md#unit-flow). |

## Exit codes

- `0`: done, nothing to do, skipped (no consent), or a status-only command.
- `1`: refused, or a restack paused. Steps finished before the refusal (a catch-up push, a fold,
  earlier merges) stay done; the refusal report shows only its `refused:` line, so check them
  read-only.
- `2`: bad input found before the command runs (a unit or selector input, a flag combination), or
  the command is not available in this install. The same reasons found later, inside a
  checkpoint's fold step, a `hotfix` or `merge-chain --until`, exit 1.
