---
name: ai-kit-commit-fold
description: "Folds a finished GSD or superpowers plan's task commits into one commit per logical feature (backup tag, tree-equality check), reports which plans are still unfolded, and runs ai-kit's stacked unit flow: start or brief a unit branch, check it before execution, fold and push checkpoints under push consent, mark the draft PR ready, restack after a lower unit moves, start a hotfix unit, run the owner's merge chain, list recorded units, install the GSD hooks. Use when a plan's task commits should become feature commits, when asked which plans are unfolded or which units and branches exist, before GSD plan-phase or execute-phase in a unit-flow repo, or when a phase or superpowers plan's branch needs starting, pushing, readying, restacking or merging, even without the word fold. Not for squashing a branch, interactive rebases, a plain git push or gh pr create outside a recorded unit, a bare index refresh, or an ordinary hotfix commit."
---

# ai-kit-commit-fold

Folds the commits of one finished plan into one commit per logical feature, and runs the unit flow
that pushes a unit's checkpoints and opens its PR. Every command is `scripts/fold.py` in this
skill's folder (`fold.py --help` lists examples and exit codes); the folding rules live in
`references/folding-policy.md`, read to explain a grouping, never to fold by hand. Load the other
references only when needed:

- `references/unit-contract.md`: before writing `--unit` or `--checkpoint` JSON, on a refusal
  reason no table below lists (its Reason codes and Restack sections), or to read the stack record.
- `references/adapter-guide.md`: to run a unit by hand without its orchestrator (the inline
  superpowers order and `FOLD_BASE`), to check GSD hook order, or to wire another planning system.

## Choose the task

1. A question (which plans are unfolded, which units exist, which branches are gone) gets a
   read-only command: `fold.py status --phase N` or `fold.py show --all`. Never fold to answer it.
2. When `fold.py show --all` lists the unit, fold through `fold.py checkpoint` (Unit flow), never
   through the standalone forms.
3. Otherwise run the standalone fold below.

## Run the fold

- `fold.py gsd --phase N` folds each finished plan of a GSD phase, in plan order.
- `fold.py superpowers --plan FILE [--base SHA]` folds a finished superpowers plan branch from
  `--base` to HEAD.
- `fold.py fold <checkpoint.json|->` folds one checkpoint that another spec system supplies.

Before a `gsd` or `superpowers` fold:

- Confirm the branch is the intended one and its PR has not merged, for example with
  `gh pr view <branch> --json state` (`MERGED` means stop): these forms pass no merged-branch list.
- `gsd --phase N` rewrites every finished plan of the phase. When the user named one plan, run
  `fold.py status --phase N` first; if another plan shows `unfolded`, ask whether to fold the whole
  phase. Never narrow or widen the rewrite by hand.
- For `superpowers`, pass `--base` whenever the branch holds work from before the plan; without it
  the range starts at the merge base with the base branch (detected from `.planning/config.json`
  `git.base_branch`, then `origin/HEAD`, then `main` or `master`; `--base-branch NAME` overrides
  it). If the range is unclear, stop and ask.

`fold.py index` and `fold.py gsd-health` are maintenance commands that hooks and gates run; the
`gsd-tools ai-kit-fold run --phase N` verb runs the `gsd` form. Add `--repo DIR` for another
repository. Where the host has a subagent, dispatch the fold to it
with this instruction: "run `python3 <skill>/scripts/fold.py <form> --repo <repo> --mode subagent`
and reply with its output only", then relay its report verbatim. On a host without subagents, run
the same command yourself with `--mode inline`. The outcome line ends with the `--mode` value it
was given, in parentheses.

## Read the report

Each fold prints five lines. A fold that ran (the `gsd` eval repository; the count after the
arrow includes commits above the plan that are replayed unchanged):

```
fold 07-01: refs/heads/gsd/phase-07-sample-parser
commits: 5 -> 2 (grouping: rules; merged t1+t2: src/parser.py with its test)
tree: equal 9ce9d0309d6a
tag: ai-kit-fold/07-01/c4373cad8f1e
outcome: 07-01 folded (inline)
```

With nothing to fold (fewer than two commits in the range) the report shows `tree: not checked`,
`tag: none` and `outcome: <unit> nothing to fold (<mode>)`; a refusal ends
`outcome: <unit> refused <reason> (<mode>)`. `fold.py fold` with an unreadable checkpoint prints
`fold: cannot read checkpoint: ...` and exits 2. A refusal changes nothing in the fold that
refused. `fold.py gsd --phase N` folds plan by plan: plans before the refused one may already be
folded, each with its own report printed before the refusal. Relay every report in order, name the
plans already folded, and never move the branch back to its pre-command tip. Report the reason to
the user and stop:

| Reason | What to tell the user |
|--------|-----------------------|
| `dirty_tree` | Tracked files have uncommitted changes. Ask the user to commit or discard them, then re-run. |
| `branch_moved` | The branch is no longer at the tested tip. Re-run from its current tip. |
| `no_base_branch` | Neither the base branch nor its `origin/` copy resolves. Ask which base branch to use, then set `git.base_branch` in `.planning/config.json` (`gsd`) or pass `--base-branch NAME` (`superpowers`). |
| `range_on_base_branch` | The range sits on the base branch, which is never rewritten. Do not fold. |
| `range_on_merged_branch` | The range is on a branch whose PR has merged, which is never rewritten. Do not fold. The unit flow's checkpoint passes the recorded merged unit branches and refuses it; the `gsd` and `superpowers` forms pass none, so check the PR yourself. |
| `foreign_merge` | A merge in the range is not one of the plan's own merge-backs (`superpowers` allows none), or a later merge forks from inside the range. Ask the user to review it. |
| `plan_not_contiguous` | Another plan's commit sits inside this plan's run. Ask the user to review the history. |
| `detached_head` | HEAD is not on a branch. Ask the user to check out a branch. |
| `tree_mismatch` | The folded tree differs from the tested tree, so the branch did not move. Report it as a bug. |
| `tag_exists` | The backup tag name points at another commit. Report it; do not delete the tag. |
| `policy_missing` | The folding policy text is missing or empty. Report it; do not fold. |
| `bad_checkpoint` | The plan, phase, checkpoint or `--base` input does not parse or resolve. Fix the input. |
| `git_error` | Git failed. The parenthesis on the `commits:` line carries git's first error line. Report it. |

## Unit flow

A unit is one planned piece of work: a GSD phase, or a superpowers plan. Its life, run by hand
(for a GSD phase the hooks and the numbered steps in GSD hooks run it):

1. Check push consent and its scope (Push consent) before the first command that can push.
2. `fold.py start <selector>` before the unit's first commit; it also runs the start boundary.
3. `fold.py boundary <selector> --point plan` before planning.
4. Before execution, `fold.py guard <selector>`, then `git branch --show-current` must name the
   unit's branch.
5. `fold.py checkpoint <selector>` after each finished chunk of work; `--final` on the last one.
6. Once verification has passed, `fold.py ready <selector>`.
7. `fold.py merge-chain` only when the owner asks.

The flow takes a unit as unit JSON (`--unit FILE|-`) or by selector: `--phase N` for GSD,
`--plan FILE` for superpowers, `--unit-id ID` for a recorded unit. A unit command prints the flow
report: first line `flow <command> <unit>: <branch>`, last line `outcome:`. Three outputs differ: a
selector that does not parse or resolve prints the one line `flow <command>: refused: <reason>:
<detail>` (exit 2 for bad input, else 1); `show` prints `state:` and `pr:`; `show --all` prints the
unit lines below.

- `fold.py start <selector>`: create the unit's branch on the stack top and check it out. Re-run on
  a recorded unit (a re-discuss), it reuses an open, finished or ready unit, recreating a deleted
  branch at its recorded tip. A merged unit, or a finished or ready one whose branch cannot be
  reused, is only reported (exit 0, HEAD stays), though the sync and push catch-up that run first
  may have moved other units: to only look, use `fold.py show`. An open unit that cannot be reused
  refuses `wrong_parent` or `branch_missing`; a new unit can refuse `stale_parent` or
  `unrecorded_head` before anything moves. Details: `references/unit-contract.md`, "Start and local
  planning commits".
- `fold.py guard <selector>`: read-only for the flow (with `--phase`, GSD's own phase query runs
  first, as for every `--phase` command). It refuses `wrong_parent` when the unit's recorded parent
  tip is not an ancestor of its branch. It never compares the parent branch's current tip, and it
  passes when the unit branch is missing, so also check that `git branch --show-current` names the
  unit's branch; stop on any refusal.
- `fold.py checkpoint <selector> [--checkpoint FILE|-] [--base REV] [--final]`: fold the
  checkpoint's commits and push the branch. `--base` is valid only with `--plan`. With `--unit` or
  `--unit-id` the checkpoint file is required (give a file, not `-`, when `--unit -` reads stdin);
  check it parses before the call, since the sync may push pending units first. With `--phase`,
  `--plan` or `--unit`, an unrecorded unit is started first when HEAD is on its branch, else it
  refuses `not_started`; `--unit-id` always needs a recorded unit.
- PRs: the first push opens the draft PR only when the primary remote's URL is on github.com and
  `gh` is installed and signed in. Otherwise the push still happens, the report says
  `no PR opened: <reason>` or `PR step failed: pr_failed: <gh's first line>`, and the outcome is
  still `done` with exit 0. Read `pr:` in `fold.py show` before saying a PR is open or ready. With
  `pr: none` on a github.com remote, stop before `ready` and tell the owner: the next checkpoint
  that pushes new commits retries the PR once `gh` works, an unchanged checkpoint stops at
  `nothing to push` first, `ready` would mark the unit with `no PR to mark ready`, and
  `merge-chain` refuses `no_pr`. Never open the PR by hand: the flow would not record it.
- `fold.py ready <selector>`: mark the draft PR ready for review. It refuses `signal_order` before
  the unit is finished or while a lower unit is not ready. Only with `--phase` does it read GSD's
  verification and refuse `not_verified` until it has passed; with any other selector, confirm
  verification passed yourself first.
- `fold.py show <selector>`: read-only. Prints the unit's `state:` and `pr:`.
- `fold.py show --all`: read-only. One line per recorded unit in stack order,
  `unit <id> branch <branch> parent <parent> state <state> exists <yes|no> tip <sha12|none>`, or
  `units: none`.
- `fold.py boundary <selector> --point start|plan|wave` (or `--next` before a unit exists): refresh
  this checkout's codebase-memory-mcp index and graphify graph, then rewrite `.aikit/brief/SKILL.md`,
  the brief the next agents read. It adds `.aikit/` to `.git/info/exclude` and reports that as a
  `note:`. A `note:` naming `.graphifyignore` means the boundary added `.planning/milestones/` to
  it: commit that file on the unit branch before the next checkpoint, or the checkpoint refuses
  `dirty_tree`; never discard it.

The stack and settings commands:

- `fold.py hotfix --target BRANCH --name SLUG`: start a hotfix unit from its target. It never joins
  the stack.
- `fold.py restack [--continue [--note PATH=HOW ...] | --abort]`, after a plain commit on a lower
  unit:
  - a lower unit moved: the units above it are rebased onto its new tip, keeping their own
    commits, and nothing is pushed; the next checkpoint or `start` catch-up pushes the new tips
    under push consent (never a unit's first push);
  - only the remote trunk moved: the stack is rebased onto it and pushed under push consent;
  - a conflict pauses the stack: see Cascade conflicts. `restack --abort` restores every branch
    and the stack record as they were when the command started (a pause that a checkpoint's own
    restack started keeps that checkpoint's fold).
- `fold.py merge-chain [--until UNIT_ID | --unit-id HOTFIX_ID]`: merge the stack's PRs in order.
  See Hotfix and merge chain.
- `fold.py settings show` and `fold.py settings set [--remote NAME] [--target BRANCH ...] [--gate "CMD" ...]`:
  read or set the remote, the target branches and the project's gates. `--target` and `--gate`
  replace the whole list: to add one, pass every entry from `settings show` plus the new one.
- `fold.py consent grant [--add-exclude] | revoke | status`: push consent. See Push consent.

A refusal stops the command. Steps it finished before the refusal (a catch-up push, a fold,
earlier merges) stay done, but a refusal report shows only its `refused:` line, so it may not list
them. Never infer from the report that an unlisted push or merge did not happen: before re-running,
check the unit's local tip, remote tip and PR state read-only (`fold.py show --all`,
`git ls-remote`, `fold.py show <selector>`). Next steps for the common reasons:

| Reason | Next step |
|--------|-----------|
| `settings_not_ignored` | `.aikit/flow.json` is not ignored. Ask the owner: `fold.py consent grant --add-exclude`, or `.aikit/` in `.gitignore`. |
| `no_remote` | The settings remote is not configured. Ask which remote (`fold.py settings set --remote NAME`), or work on without the flow. |
| `no_trunk` | The target has no remote-tracking ref. `git fetch` the remote, then re-run. |
| `stale_parent` | The newest unmerged unit's branch is gone. Show the owner the report and stop; never recreate the branch or edit the stack record by hand. With the owner's go-ahead, `fold.py start --unit-id <that unit>` recreates it at its recorded tip, when the record holds one. |
| `unrecorded_head` | HEAD is an unrecorded branch with commits the trunk lacks. Show the owner the listed commits and stop; the owner moves them or switches branch, then re-run `start`. |
| `wrong_parent` | The branch left its recorded parent. Show the owner; never move it by hand. |
| `branch_missing` | An open unit's branch is gone and the record holds no tip for it. Show the owner and stop. |
| `not_started` | The unit is not recorded. Run `fold.py start` with the same selector, then re-run. |
| `ref_mismatch` | HEAD or the checkpoint's `ref` is not the unit branch. Switch to the unit branch, or fix the file. |
| `signal_order` | The unit is not finished, or a lower unit is not ready. Finish (`checkpoint --final`) or ready the lower unit first. |
| `not_verified` | GSD verification has not passed. Wait for the verifier's `passed`. |
| `no_consent` | `merge-chain` needs push consent. Ask the owner (Push consent). |
| `no_pr` | A unit has no recorded PR. Show the owner; the next checkpoint of that unit that pushes new commits retries its PR step. |
| `conflict` | The command's sync stopped on a rebase conflict and paused the stack. Follow Cascade conflicts, then re-run the same command (with `--final` if it had it). |
| `stale_lease` | The remote branch moved since the flow's push. Show the owner; never force. |
| `plan_not_carried` | Stop and show the owner the commands the report prints; never run them yourself. After the owner carries the commits, re-run `start`; it then records no carried commits, so pass the last carried commit as `--base` to the `--plan` checkpoint. |
| `restack_pending` | Run `fold.py restack --continue` or `--abort` first. |
| `chain_locked` | Another merge chain holds the lock. Wait and re-run; never delete the lock file: it stays after every run, and deleting it does not release a running holder. |
| `branch_in_worktree` | Another worktree holds that branch. Ask the owner to switch it away. |

## Push consent

The flow pushes branches and opens PRs only with push consent, which is granted once per repository
and covers every later push the flow makes there: a `start`, `checkpoint`, `ready`, `hotfix`,
`restack` or `merge-chain` can also push other units' branches (pending tips, or a stack rebased
onto a moved trunk) through its sync and catch-up.

1. Before the first command that can push, run `fold.py consent status` (read-only).
   Without push consent, ask the owner once. Name what is pushed (the unit branches, to the remote, with their
   PRs) and the revoke command, `fold.py consent revoke`. A unit with `mvp: true` and no unmerged
   unit below differs: its checkpoint fast-forwards the unit's target branch and pushes it, and no
   PR is expected (a checkpoint skipped without push consent is caught up as a unit-branch push
   first). Name that target too; if the owner approved unit-branch pushes only, or the remote or
   branches that would move are unclear, ask again before that command.
2. Never grant push consent yourself. Run `fold.py consent grant` only after the owner says yes.
   `--add-exclude` also adds `.aikit/` to `.git/info/exclude`; use it only when the owner asks. A
   boundary (and so `start`) already adds it and reports the `note:`.
3. Without push consent the flow still folds locally and lists each skipped push as
   `skipped: <unit> push <branch>`; the outcome is `skipped (no consent)`. `ready` lists
   `skipped: <unit> ready` and leaves the unit unready (re-run it later); `merge-chain` refuses
   `no_consent`; the flow fetches nothing, so a `hotfix` starts from the last fetched target.
   `fold.py consent grant` itself pushes nothing: the
   next `start`, `checkpoint` or `ready` pushes the skipped tips in stack order, and an upper unit
   waits (`kept <ids> pending: ...`) until the units below it are pushed.

## Cascade conflicts

A `restack` that stops on a conflict leaves the stack paused. Dispatch the resolution to a subagent
where the host has one, otherwise do it yourself:

1. For each listed file, keep both sides' intent; merge `.planning/` files by content, keeping both
   sides' entries. Resolve a code file only when both sides' changes can be kept together; when
   they rewrite the same statements in incompatible ways, run `fold.py restack --abort` and report.
   Never edit a file outside the conflict list.
2. Run `fold.py restack --continue --note <path>=<how>` once, with one `--note` per resolved file.
   A `bad_resolution` refusal that names files keeps the stack paused: fix only those files (for a
   file outside the conflict list, undo your change to it), then rerun `--continue`. One that
   names a branch which moved after the resolution was saved has
   already restored every branch and cleared the paused state: report the restore to the owner and
   ask before a new `restack`; never rerun `--continue` on the cleared state.
3. `--continue` runs the project's gates before any push and the report's `gates:` line names each
   one (a GSD project adds `gsd-tools validate health`). A `gate_failed` refusal has restored every
   branch: report the failing gate to the owner.
4. On a `no_gates` refusal the stack stays local and unpushed. Tell the owner to set a gate with
   `fold.py settings set --gate "CMD"`; set gates yourself only when the owner asks. Then rerun
   `fold.py restack --continue`.

## Hotfix and merge chain

- Hotfix targets come from the settings (`fold.py settings show`). `fold.py hotfix --target BRANCH
  --name SLUG` creates branch `hotfix/<SLUG>` with unit id `<SLUG>` off the target. A phase or
  plan started while HEAD is on that branch joins it (`joins hotfix unit <id>`) and records no unit
  of its own. Push the hotfix with `fold.py checkpoint --unit-id <SLUG> --checkpoint FILE` on its
  branch, then `fold.py ready --unit-id <SLUG>`.
- `fold.py merge-chain` (or `--unit-id <hotfix id>` for one hotfix) merges PRs. Run it only when the
  owner asks. Its report lists `merged: <unit> (#<pr>)` per merged unit and, when it stops early,
  `stopped at <unit>: <reason>`; its outcome line says `done` either way, so report those lines.
  After each merge it deletes that unit's remote and local branch and its backup tags (the policy's
  FOLD-6) and fast-forwards the local target.

## GSD install

Install the fold into a GSD project with the project's own gsd-tools. Below, `gsd-tools` means
`node .claude/gsd-core/bin/gsd-tools.cjs` run from the project root.

1. `gsd-tools capability install <this skill>/gsd/ai-kit-commit-fold --scope project`.
   The path must start with `./`, `../` or `/`: gsd-tools reads a bare relative path as a registry
   name and refuses it. Without `--yes` it installs nothing: it prints `"status": "aborted"` and
   what the capability adds (a command module the GSD CLI loads) and exits 1. Show that to the
   owner and ask.
2. After a yes, run the same command with `--yes`. Treat `.gsd/capabilities/ai-kit-commit-fold/` and
   `.gsd-capabilities.json` as the repository's ignore rules say: where they are ignored (ai-kit
   keeps both local), never force-add them, and each fresh clone repeats `--yes` after the owner
   approves. Never use `--scope global`, and never leave `--scope` out (it defaults to global):
   a user-level install loads the module into every GSD project on the machine.
3. Hand the unit brief to GSD's agents: for each of gsd-phase-researcher, gsd-planner and gsd-executor,
   read `gsd-tools config-get agent_skills.<agent>` without `--raw` (raw prints a one-entry list as a
   bare string; a missing key fails or prints nothing, so count it as `[]`), append `".aikit/brief"`
   when it is absent, and write the whole list back with
   `gsd-tools config-set agent_skills.<agent> '<json list>'`. config-set replaces the array, so keep
   every existing entry in order.

## GSD hooks

The installed capability registers these GSD hook points:

- `discuss:pre` step: `ai-kit-fold start`. It creates the unit's branch before the phase's first
  commit, then runs the boundary (index refresh and brief) for the unit's start; with
  `workflow.use_worktrees` on it first runs `gsd-tools worktree set-baseref`. GSD runs this hook
  before it creates a missing phase directory, so for a new phase it prints
  `flow start: refused: bad_checkpoint: phase dir not found ...`: run
  `gsd-tools ai-kit-fold start --phase N` yourself once the directory exists, before its first commit.
- `plan:pre` contribution: text the planner acts on; this capability registers no command step
  there. It tells the planner to run `gsd-tools ai-kit-fold boundary-plan --phase N` first, and to
  put the `Unit brief:` line in every plan's `<objective>`.
- `execute:wave:pre` step: `ai-kit-fold boundary-wave`. It runs the boundary before the first
  execution wave and skips once wave 1 is finished.
- `execute:wave:post` step: `ai-kit-fold checkpoint`. After each wave's merge-back it folds the
  finished plans and pushes the branch, under push consent.
- `ship:pre` gate (blocking): `ai-kit-fold ship`. It always refuses GSD's own ship: `not_ready`
  until the unit is ready or merged, then `ship_redirect`, which sends the owner to
  `fold.py merge-chain`. The
  install prompt does not show gates, so this one is named here.

This capability registers no step for three commands, so run these yourself, as numbered
instructions:

1. Before plan-phase: `gsd-tools ai-kit-fold boundary-plan --phase N` (run `gsd-tools ai-kit-fold start --phase N`
   first when discuss was skipped).
2. Before execute-phase: `gsd-tools ai-kit-fold guard --phase N`, then `git branch --show-current` must
   name the unit's recorded branch. On any refusal or a different branch, stop. When the run
   delegates plans to a cross-AI executor, also run `gsd-tools ai-kit-fold boundary-wave --phase N` first:
   GSD delegates before any wave hook runs.
3. After the verifier reports `passed`: `gsd-tools ai-kit-fold ready --phase N`.

Every step is registered with `onError: skip`, so GSD goes on after a failed one. When a step's
output ends `refused ...` or says `nothing folded (install ai-kit-commit-fold)`, stop before the
next commit and show it to the owner.

## Missed folds

A GSD hook can be skipped. At phase verification, run `fold.py status --phase N` (read-only;
nothing runs it for you). It prints
one line per plan: `<plan>: folded`, `unfolded (<n> commits)`, `nothing to fold (1 commit)`,
`unfinished` or `no commits`. A single `status: <reason>` line means it could not read the phase
(it still exits 0): relay it as no inventory, never as a clean phase. Fold an `unfolded` plan with
`gsd-tools ai-kit-fold checkpoint --phase N`: only `checkpoint` pushes under push consent and, once
every plan has its SUMMARY, marks the unit finished. A never-started unit is started by that
checkpoint when HEAD is on the phase branch; `ready` then still needs the unit finished, the
units below ready and verification passed. Use `fold.py gsd --phase N`
only off a unit branch, in a repository without the unit flow.

## Grouping

The script groups features by rule; when the `jev-fast-decision` skill is installed it may ask that
skill for a proposal first, one call per commit (each can wait up to 130 seconds). A low answer,
a `needs_fallback` answer or no answer keeps the rule grouping, and the `commits:` line names the
source (`grouping: rules` with a `jev:` note on why, or `grouping: jev`). Never regroup by hand:
no agent decides this choice, so jev-fast-decision's low-answer rule does not apply here.

## NEVER

- Never move a branch or run a printed carry or cherry-pick command after a refusal; the owner decides, because the flow records each unit's parent tip and a hand move breaks it.
- Never fold the base branch or a branch whose PR has merged: their commits are already on the target, so a rewrite forks history.
- Never push without push consent. The owner's approval is the only record that pushes are wanted.
- Never force-push by hand; the flow pushes with an explicit lease.
- Never merge a PR outside the owner-started merge chain, and never squash or rebase-merge: either rewrites the commits whose tips the stack record holds, so the units above cannot restack.
- Never set gates yourself unless the owner asks, and never install the capability at global scope.
- Never remove the `Ai-Kit-Fold:` trailer from a folded commit: `fold.py status` and later folds read it to tell a folded plan from an unfolded one, so a stripped trailer gets the plan folded again.

## Evidence

- `gh pr view [<number> | <url> | <branch>] --json state` exists in gh 2.101.0 (`gh pr view --help`, checked 2026-12-01); the merge chain itself treats a `MERGED` state as merged.
- `capability install` without `--yes` on gsd-core 1.22.0 (`bin/lib/capability-command-router.cjs`, read 2026-12-01): an executable capability prints `status: aborted` and its disclosure, exits 1, and asks for a re-run with `--yes`.
