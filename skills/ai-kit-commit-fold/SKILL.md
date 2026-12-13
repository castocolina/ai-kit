---
name: ai-kit-commit-fold
description: "Folds a finished GSD or superpowers plan's commits into one commit per logical feature (backup tag, tree-equality check), reports which plans are still unfolded, and runs ai-kit's unit flow for stacked phase branches: start a unit branch, run the unit boundary (codebase-memory-mcp and graphify refresh, unit brief), fold and push checkpoints under push consent, mark the draft PR ready, restack, start a hotfix unit, run the owner's merge chain, install the GSD hooks. Use when a plan's task commits should be regrouped into feature commits, when asked which plans are unfolded, before plan-phase or execute-phase of a GSD phase in a unit-flow repo, or when a GSD phase or superpowers plan there needs its branch started, briefed, pushed, readied, restacked or merged, even without the word fold. Not for squashing a branch, interactive rebases, a plain git push or gh pr create outside a recorded unit, a bare codebase-memory-mcp or graphify run, or an ordinary hotfix commit."
---

# ai-kit-commit-fold

Folds the commits of one finished plan into one commit per logical feature, and runs the unit flow
that pushes a unit's checkpoints and opens its PR. Every fold goes through `scripts/fold.py`; the
rules live in `references/folding-policy.md`, read to explain a grouping, never to fold by hand.
When a flow report ends `refused <reason>` and the reason is in no table below, or when writing a
checkpoint file, read `references/unit-contract.md`. Read `references/adapter-guide.md` only when
wiring a planning system other than GSD or superpowers. Load neither for a plain fold.

## Run the fold

The engine is `scripts/fold.py` in this skill's folder. It has three forms:

- `fold.py gsd --phase N` folds each finished plan of a GSD phase, in plan order.
- `fold.py superpowers --plan FILE [--base SHA]` folds a finished superpowers plan branch.
- `fold.py fold <checkpoint.json|->` folds one checkpoint that another spec system supplies.

Before a `gsd` or `superpowers` fold, confirm the branch is the intended one and its PR has not
merged: these forms pass no merged-branch list. For `superpowers`, pass `--base` whenever the branch
holds work from before the plan; without it the range starts at the base branch's merge base. If the
range is unclear, stop and ask. A recorded unit folds through `fold.py checkpoint` instead.

Add `--repo DIR` for another repository. Where the host has a subagent, dispatch the fold to it
with this instruction: "run `python3 <skill>/scripts/fold.py <form> --repo <repo> --mode subagent`
and reply with its output only", then relay its report verbatim. On a host without subagents, run
the same command yourself with `--mode inline`. The report's last line says which mode ran.

## Read the report

The fold's report has five lines: the unit, the counts with the grouping source, the tree check, the
backup tag and the outcome. A refusal changes nothing in the fold that refused, so its branch
stays where that fold found it. `fold.py gsd --phase N` folds plan by plan: plans before the
refused one may already be folded, each with its own report printed before the refusal. Relay
every report in order, name the plans already folded, and never move the branch back to its
pre-command tip. Report the reason to the user and stop:

| Reason | What to tell the user |
|--------|-----------------------|
| `dirty_tree` | Tracked files have uncommitted changes. Ask the user to commit or discard them, then re-run. |
| `branch_moved` | The branch is no longer at the tested tip. Re-run from its current tip. |
| `no_base_branch` | Neither the base branch nor its origin copy resolves. Ask which base branch to use. |
| `range_on_base_branch` | The range sits on the base branch, which is never rewritten. Do not fold. |
| `range_on_merged_branch` | The range is on a branch whose PR has merged, which is never rewritten. Do not fold. The unit flow's checkpoint passes the recorded merged unit branches and refuses it; the `gsd` and `superpowers` forms pass none, so check the PR yourself. |
| `foreign_merge` | A merge in the range is not one of the plan's own merge-backs. Ask the user to review it. |
| `plan_not_contiguous` | Another plan's commit sits inside this plan's run. Ask the user to review the history. |
| `detached_head` | HEAD is not on a branch. Ask the user to check out a branch. |
| `tree_mismatch` | The folded tree differs from the tested tree, so the branch did not move. Report it as a bug. |
| `tag_exists` | The backup tag name points at another commit. Report it; do not delete the tag. |
| `policy_missing` | The folding policy text is missing or empty. Report it; do not fold. |
| `bad_checkpoint` | The plan, phase, checkpoint or `--base` input does not parse or resolve. Fix the input. |
| `git_error` | Git failed. The report's first error line says how. Report it. |

## Unit flow

A unit is one planned piece of work: a GSD phase, or a superpowers plan. The flow takes it as unit
JSON (`--unit FILE|-`) or by selector: `--phase N` for GSD, `--plan FILE` for superpowers, and
`--unit-id ID` for a unit already recorded. Each command prints the flow report: its first line is
`flow <command> <unit>:` and its last line is `outcome:`.

- `fold.py start <selector>`: create the unit's branch on the stack top, or reuse it. Run it before
  the unit's first commit. Re-running it on a recorded unit (a re-discuss) reuses an open, finished
  or ready unit, recreating a deleted branch at its recorded tip. A merged unit, or a finished or
  ready one whose branch cannot be reused, is reported with exit 0 and is not checked out or
  recreated, though the sync and push catch-up that run first may have moved other units (to only
  look, use `fold.py show`); check the branch and the report before writing. An open one
  still refuses `wrong_parent` or `branch_missing`. Before it syncs, a new unit is refused
  `stale_parent` or `unrecorded_head` (table below); its sync also restacks the units above a lower
  unit that moved.
- `fold.py guard <selector>`: read-only. It refuses `wrong_parent` when the unit's recorded parent
  tip is not an ancestor of its branch. It never compares the parent branch's current tip, and it
  passes when the unit branch is missing, so also check that `git branch --show-current` names the
  unit's branch; stop on any refusal.
- `fold.py checkpoint <selector> [--checkpoint FILE|-] [--base REV] [--final]`: fold the
  checkpoint's commits and push the branch. At the first push it opens the draft PR only when the
  primary remote is on GitHub and `gh` is installed and signed in; otherwise the push still happens
  and the report says `no PR opened: <reason>`. Read `pr:` in `fold.py show` before saying a PR is
  open or ready. With none on a GitHub remote, stop before `ready` and tell the owner: signing in
  does not retry it, since an unchanged checkpoint stops at `nothing to push` before the PR step,
  and `ready` would mark the unit with `no PR to mark ready`.
  `--final` marks the unit finished. `--base` is valid only with `--plan`. With `--unit` or
  `--unit-id` the checkpoint file is required (give a file, not `-`, when `--unit -` reads stdin);
  check it parses before the call, since the sync may push pending units first. An unrecorded unit is started first when HEAD
  is on its branch; elsewhere it refuses `not_started`.
- `fold.py ready <selector>`: mark the draft PR ready for review. It refuses `signal_order` before
  the unit is finished or while a lower unit is not ready. Only with `--phase` does it read GSD's
  verification and refuse `not_verified` until it has passed; with any other selector, confirm
  verification passed yourself before running it.
- `fold.py show <selector>`: read-only. Prints the unit's `state:` and `pr:`.
- `fold.py show --all`: read-only. One line per recorded unit in stack order,
  `unit <id> branch <branch> parent <parent> state <state> exists <yes|no> tip <sha12|none>`, or
  `units: none`.
- `fold.py boundary <selector> --point start|plan|wave` (or `--next` before a unit exists): refresh
  this checkout's codebase-memory-mcp index and graphify graph, then rewrite `.aikit/brief/SKILL.md`, the brief
  the next agents read. `start` runs it itself. It also adds `.aikit/` to `.git/info/exclude` and
  reports that as a `note:`. A `note:` naming `.graphifyignore` means the boundary added
  `.planning/milestones/` to it: commit that file on the unit branch before the next checkpoint, or
  the checkpoint refuses `dirty_tree`; never discard it.

The stack and settings commands:

- `fold.py hotfix --target BRANCH --name SLUG`: start a hotfix unit from its target. It never joins
  the stack.
- `fold.py restack [--continue [--note PATH=HOW ...] | --abort]`: after a plain commit on a lower
  unit, restack the units above it onto the new tip in a local pass that pushes nothing, keeping
  every unit's own commits; in that command a moved remote trunk is also rebased without a push, and
  the next checkpoint or `start` catch-up under push consent pushes the pending tips, the catch-up
  only above units pushed at their local tips (a restack never makes a unit's first push); with no
  lower unit moved, a moved remote trunk is cascaded and pushed under push consent as before;
  `restack --abort` restores every branch and the stack record as they were when the command
  started; also finish or abort a paused restack. See Cascade conflicts.
- `fold.py merge-chain [--until UNIT_ID | --unit-id HOTFIX_ID]`: merge the stack's PRs in order. See
  Hotfix and merge chain.
- `fold.py settings show` and `fold.py settings set [--remote NAME] [--target BRANCH ...] [--gate "CMD" ...]`:
  read or set the remote, the target branches and the project's gates.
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
| `stale_parent` | The newest unmerged unit's branch is gone. Show the owner the report and stop; never recreate the branch or edit the stack record by hand. |
| `unrecorded_head` | HEAD is an unrecorded branch with commits the trunk lacks. Show the owner the listed commits and stop; the owner moves them or switches branch, then re-run `start`. |
| `wrong_parent` | The branch left its recorded parent. Show the owner; never move it by hand. |
| `stale_lease` | The remote branch moved since the flow's push. Show the owner; never force. |
| `plan_not_carried` | Stop and show the owner the commands the report prints; never run them yourself. After the owner carries the commits, re-run `start`. |
| `restack_pending` | Run `fold.py restack --continue` or `--abort` first. |
| `chain_locked` | Another merge chain is running. Wait; never delete the lock. |
| `branch_in_worktree` | Another worktree holds that branch. Ask the owner to switch it away. |

## Push consent

The flow pushes branches and opens PRs only with push consent, which is granted once per repository.

1. Before the first push, ask the owner once. Name what is pushed (the unit branches, to the remote,
   with their PRs) and the revoke command, `fold.py consent revoke`. A unit with `mvp: true` and no
   unmerged unit below differs: its checkpoint fast-forwards the unit's target branch and pushes it,
   and no PR is expected. Name that target too; if the owner approved unit-branch
   pushes only, ask again before that checkpoint.
2. Never grant push consent yourself. Run `fold.py consent grant` only after the owner says yes.
   `--add-exclude` also adds `.aikit/` to `.git/info/exclude`; use it only when the owner asks. A boundary (and so `start`) already adds it and reports the `note:`.
3. Without push consent the flow still folds locally and lists each skipped push as
   `skipped: <unit> push <branch>`; the outcome is `skipped (no consent)`. When push consent is
   granted later, the skipped checkpoints are pushed in stack order.

## Cascade conflicts

A `restack` that stops on a conflict leaves the stack paused. Dispatch the resolution to a subagent
where the host has one, otherwise do it yourself:

1. For each listed file, keep both sides' intent; merge `.planning/` files by content, keeping both
   sides' entries. Never edit a file outside the conflict list.
2. Run `fold.py restack --continue --note <path>=<how>` once, with one `--note` per resolved file.
   If a file cannot be resolved with confidence, run `fold.py restack --abort` and report it.
   A `bad_resolution` refusal that names files keeps the stack paused: fix only those files, then
   rerun `--continue`. One that names a branch which moved after the resolution was saved has
   already restored every branch and cleared the paused state: report the restore to the owner and
   ask before a new `restack`; never rerun `--continue` on the cleared state.
3. Read the `gates:` line of the report: it names every gate that ran (a GSD project adds
   `gsd-tools validate health`).
4. On a `no_gates` refusal the stack stays local and unpushed. Tell the owner to set a gate with
   `fold.py settings set --gate "CMD"`; set gates yourself only when the owner asks. Then rerun
   `fold.py restack --continue`.

## Hotfix and merge chain

- Hotfix targets come from the settings. `fold.py hotfix` branches a hotfix unit off its target.
- `fold.py merge-chain` (or `--unit-id <hotfix id>` for one hotfix) merges PRs. Run it only when the
  owner asks, and report where the chain stopped.

## GSD install

Install the fold into a GSD project with the project's own gsd-tools:

1. `node .claude/gsd-core/bin/gsd-tools.cjs capability install <this skill>/gsd/ai-kit-commit-fold --scope project`.
   The path must start with `./`, `../` or `/`: gsd-tools reads a bare relative path as a registry name
   and refuses it. It asks for approval, because the capability loads a command module into the GSD CLI.
   Ask the owner.
2. After a yes, run the same command with `--yes`. Treat `.gsd/capabilities/ai-kit-commit-fold/` and
   `.gsd-capabilities.json` as the repository's ignore rules say: where they are ignored (ai-kit
   keeps both local), never force-add them, and each fresh clone repeats `--yes` after the owner
   approves. Never use `--scope global`.
3. Hand the unit brief to GSD's agents: for each of gsd-phase-researcher, gsd-planner and gsd-executor,
   read `node .claude/gsd-core/bin/gsd-tools.cjs config-get agent_skills.<agent>` without `--raw` (raw
   prints a one-entry list as a bare string; a missing key fails or prints nothing, so count it as `[]`),
   append `".aikit/brief"` when it is absent, and write the whole list back with
   `config-set agent_skills.<agent> '<json list>'`. config-set replaces the array, so keep every existing
   entry in order.

## GSD hooks

The installed capability registers these GSD hook points:

- `discuss:pre` step: `ai-kit-fold start`. It creates the unit's branch before the phase's first
  commit, then runs the boundary (index refresh and brief) for the unit's start.
- `plan:pre` contribution: text the planner acts on; GSD runs no command at `plan:pre`. It tells the
  planner to run `gsd-tools ai-kit-fold boundary-plan --phase N` first, and to put the `Unit brief:`
  line in every plan's `<objective>`.
- `execute:wave:pre` step: `ai-kit-fold boundary-wave`. It runs the boundary before the first
  execution wave and skips once wave 1 is finished.
- `execute:wave:post` step: `ai-kit-fold checkpoint`. After each wave's merge-back it folds the
  finished plans and pushes the branch, under push consent.
- `ship:pre` gate (blocking): `ai-kit-fold ship`. It always refuses GSD's own ship: `not_ready`
  until the unit is ready, then `ship_redirect`, which sends the owner to `fold.py merge-chain`. The
  install prompt does not show gates, so this one is named here.

GSD dispatches no flow command at three points, so run these yourself, as numbered instructions:

1. Before plan-phase: `gsd-tools ai-kit-fold boundary-plan --phase N` (run `gsd-tools ai-kit-fold start --phase N`
   first when discuss was skipped).
2. Before execute-phase: `gsd-tools ai-kit-fold guard --phase N`, then `git branch --show-current` must
   name the unit's recorded branch. On any refusal or a different branch, stop. When the run
   delegates plans to a cross-AI executor, also run `gsd-tools ai-kit-fold boundary-wave --phase N` first:
   GSD delegates before any wave hook runs.
3. After the verifier reports `passed`: `gsd-tools ai-kit-fold ready --phase N`.

When the `start` step's report ends `refused`, stop before the next planning commit and show the
report to the owner.

## Missed folds

A GSD hook can be skipped. Phase verification runs `fold.py status --phase N` (read-only: it lists
each plan as folded, unfolded or unfinished). Fold an unfolded plan with
`gsd-tools ai-kit-fold checkpoint --phase N`: only `checkpoint` pushes under push consent and, once
every plan has its SUMMARY, marks the unit finished. A never-started unit is started by that
checkpoint when HEAD is on the phase branch, so `ready` works afterwards. Use `fold.py gsd --phase N`
only off a unit branch, in a repository without the unit flow.

## Grouping

Features are grouped by rule. When the `jev-fast-decision` skill is installed, the fold script can
ask it for a grouping proposal through its entry point.
A `needs_fallback` answer or no answer means the script keeps its rule-based grouping.
No agent decides that choice, so jev-fast-decision's low-answer rule, which covers agent decisions
only, does not apply here. Nothing needs configuring.

## NEVER

- Never move a branch or run a printed carry or cherry-pick command after a refusal; the owner decides, because the flow records each unit's parent tip and a hand move breaks it.
- Never fold the base branch or a branch whose PR has merged.
- Never push without push consent.
- Never force-push by hand; the flow pushes with an explicit lease.
- Never merge a PR outside the owner-started merge chain, and never squash or rebase-merge.
- Never set gates yourself unless the owner asks, and never install the capability at global scope.
- Never remove the `Ai-Kit-Fold:` trailer from a folded commit.

## Evidence

- Low-answer outcome amended 2026-11-23: the fold script keeps its rule-based grouping; jev-fast-decision's low-answer rule covers agent decisions only.
