# Commit folding procedures

This internal project-rules reference supports the generated commit folding ADR at
`docs/adr/ai-kit-commit-fold.md`. It covers folding finished GSD or superpowers plans into
logical feature commits, reporting unfolded plans and units, and managing the stacked-PR unit flow:
start, guard, checkpoint push, ready, restack, hotfix units, merge chain, unit list and GSD hook
install. Use it for those operations, including before GSD planning or execution in a unit-flow
repository. It does not cover routine branch squashes, interactive rebases, a plain push or PR
creation outside a recorded unit, a bare index refresh, or an ordinary hotfix commit.

`fold.py` means
`python3 <project-rules skill folder>/scripts/fold.py`, run in the project checkout or with `--repo DIR`
(`fold.py --help` lists examples and exit codes); the folding rules live in
`references/folding-policy.md`, read to explain a grouping, never to fold by hand. Load the other
references only when needed:

- `references/unit-contract.md`: before writing `--unit`, `--checkpoint` or `fold.py fold` JSON
  (Checkpoint JSON), on a refusal reason no table below lists (Next step by reason), before a
  hotfix or the merge chain (Hotfix and merge chain), or to read the stack record or settings.
- `references/adapter-guide.md`: to run a unit by hand without its orchestrator (the inline
  superpowers order and `FOLD_BASE`), to check GSD hook order, or to wire another planning system.

## Choose the task

Route GSD setup requests to GSD install, and explicit unit-operation requests to Unit flow.
For fold requests, choose the route below:

1. A question (which plans are unfolded, which units exist, which branches are gone) gets a
   read-only command: `fold.py status --phase N` or `fold.py show --all`. Never fold to answer it.
2. The repository uses the unit flow when `fold.py show --all` lists units, when `.aikit/flow.json`
   exists, when `.gsd-capabilities.json` lists ai-kit-commit-fold, or when the project's
   instructions say so (`units: none` alone proves nothing). There, fold through
   `fold.py checkpoint` (Unit flow), never through the standalone forms; with HEAD on the phase or
   plan branch it also starts a unit that was never recorded. If you cannot tell, ask.
3. Only when none of these holds, run the standalone fold below.

## Run the fold

- `fold.py gsd --phase N` folds each finished plan of a GSD phase, in plan order.
- `fold.py superpowers --plan FILE [--base SHA]` folds a finished superpowers plan branch from
  `--base` to HEAD.
- `fold.py fold <checkpoint.json|->` folds one checkpoint that another spec system supplies.

Before any standalone fold (`gsd`, `superpowers` or `fold`):

- Confirm the intended branch and its local tip before checking its PR: `gsd` and `superpowers`
  pass no merged-branch list, and `fold` trusts its checkpoint's `merged_refs`. For `fold`, read
  the checkpoint's `ref`, `base`, `tip` and `merged_refs` first and verify the ref and tip match
  the branch to rewrite.
- For a published branch, identify the intended PR by a verified PR URL in the intended base
  repository, or by PR number plus explicit `--repo [HOST/]OWNER/REPO`. Run
  `gh pr view <url> --json state,url,headRepositoryOwner,headRepository,headRefName,headRefOid`
  or `gh pr view <number> --repo <host/owner/repo> --json state,url,headRepositoryOwner,headRepository,headRefName,headRefOid`.
  Verify the returned URL and base repository, head repository owner and name, head branch, and
  head OID against the intended PR, source repository, branch and local tip. Never use a branch
  name alone: another remote or fork may have the same name. `MERGED` means stop; only a verified
  matching unmerged PR permits the fold. If the identity, tip or state cannot be established
  (including a missing PR, deleted remote head, unavailable `gh`, authentication or network),
  stop and ask the owner; an owner answer does not make a merged branch safe to rewrite.
- A branch known to be never pushed has no PR and may be folded without a PR lookup. No configured
  remote or missing remote branch alone does not prove this: a formerly pushed branch may have
  merged and been deleted. If publication or the absence of a PR is uncertain, stop and ask.
- `gsd --phase N` rewrites every finished plan of the phase. When the user named one plan, run
  `fold.py status --phase N` first; if another plan shows `unfolded`, ask whether to fold the whole
  phase. Never narrow or widen the rewrite by hand.
- For `superpowers`, pass `--base` whenever the branch holds work from before the plan; without it
  the range starts at the merge base with the base branch (detected from `.planning/config.json`
  `git.base_branch`, then `origin/HEAD`, then `main` or `master`; `--base-branch NAME` overrides
  it). If the range is unclear, stop and ask.

`fold.py index` and `fold.py gsd-health` are maintenance commands that hooks and gates run; the
`gsd-tools ai-kit-fold run --phase N` verb runs the `gsd` form. Add `--repo DIR` for another
repository. `--mode` belongs to the `gsd`, `superpowers` and `fold` forms only; the unit-flow
commands take none. Run the fold yourself with `--mode inline` by default. Use native subagent
mode only when delegation is authorized by the owner and the host can preserve the same execution
scope and return the complete fold report. In that case, follow the project's delegation policy and
instruct the subagent: "run `python3 <skill>/scripts/fold.py <form> --repo <repo> --mode subagent`
and reply with its complete output". The outcome line ends with the `--mode` value it was given,
in parentheses.

## Read the report

Each fold prints five lines. For inline and delegated runs, relay each five-line report verbatim
in command order, with its outcome line last. In this GSD eval report, the count after the arrow
includes commits above the plan that are replayed unchanged.

```
fold 07-01: refs/heads/gsd/phase-07-sample-parser
commits: 5 -> 2 (grouping: rules; merged t1+t2: src/parser.py with its test)
tree: equal 9ce9d0309d6a
tag: ai-kit-fold/07-01/c4373cad8f1e
outcome: 07-01 folded (inline)
```

With nothing to fold (fewer than two commits in the range) the report shows `tree: not checked`,
`tag: none` and `outcome: <unit> nothing to fold (<mode>)`; a refusal ends
`outcome: <unit> refused <reason> (<mode>)`. `tree: equal` proves the folded tip only: when one
feature uses a file that a later feature adds, an earlier folded commit may not build on its own.
Say so when you relay a fold of such a plan, and build each folded commit before calling the
history buildable (the policy's grouping limit). `fold.py fold` with an unreadable checkpoint prints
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
| `tree_mismatch` | The folded tree differs from the tested tree, so the branch did not move. Report it as a bug. |
| `tag_exists` | The backup tag name points at another commit. Report it; do not delete the tag. |
| `policy_missing` | The folding policy text is missing or empty. Report it; do not fold. |
| `detached_head`, `bad_checkpoint`, `git_error` | The reason names the fault (HEAD off a branch; an input that does not parse or resolve; git failed, with git's first error line in the `commits:` parenthesis). Report it and stop. |

## Unit flow

A unit is one planned piece of work: a GSD phase, or a superpowers plan. Its life, run by hand
(for a GSD phase the hooks and the numbered steps in GSD hooks run it):

1. Check push consent and its scope (Push consent) before the first command that can push.
2. `fold.py start <selector>` before the unit's first commit; the planning or first wave boundary
   prepares the brief.
3. `fold.py boundary <selector> --point plan` before planning.
4. Before execution, `fold.py guard <selector>`, then `git branch --show-current` must name the
   unit's branch.
5. `fold.py checkpoint <selector>` after each finished chunk of work; `--final` on the last one.
6. Once verification has passed, follow the Unit flow PR check (PRs below) before
   `fold.py ready <selector>`.
7. `fold.py merge-chain` only when the owner asks.

The flow takes a unit as unit JSON (`--unit FILE|-`) or by selector: `--phase N` for GSD,
`--plan FILE` for superpowers, `--unit-id ID` for a recorded unit. A unit command prints the flow
report: first line `flow <command> <unit>: <branch>`, last line `outcome:`. Three outputs differ: a
selector that does not parse or resolve prints the one line `flow <command>: refused: <reason>:
<detail>` (exit 2 for bad input, else 1); `show` prints `state:` and `pr:`; `show --all` prints the
unit lines below.

- `fold.py start <selector>`: create the unit's branch on the stack top and check it out. On a
  recorded unit (a re-discuss) it reuses or recovers its branch, or only reports the unit (exit 0,
  HEAD stays). It does not sync, fetch or push other units; use `fold.py show` to only look.
  Catch-up happens at `checkpoint` or `ready` under push consent. Its refusals
  are in the table below; per-state detail: `references/unit-contract.md`, "Start and local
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
- **Unit flow PR check (PRs):** the first push opens the draft PR only when the primary remote's URL is on github.com and
  `gh` is installed and signed in. Otherwise the push still happens, the report says
  `no PR opened: <reason>` or `PR step failed: pr_failed: <gh's first line>`, and the outcome is
  still `done` with exit 0. Read `pr:` in `fold.py show` before saying a PR is open or ready. An
  MVP unit whose checkpoint fast-forwarded and pushed its target expects no PR: check that the
  remote target holds the unit tip and report the unit done, with no `ready`: the next sync
  records it merged (its tip is in the remote target), and a later `merge-chain` only cleans up
  its branch and tags. Otherwise, with
  `pr: none` on a github.com remote (an MVP unit above an unmerged unit included, since it falls
  back to a draft PR), stop before `ready` and tell the owner: the next checkpoint
  that pushes new commits retries the PR once `gh` works, an unchanged checkpoint stops at
  `nothing to push` first, `ready` would mark the unit with `no PR to mark ready`, and
  `merge-chain` refuses `no_pr`. Never open the PR by hand: the flow would not record it.
- `fold.py ready <selector>`: mark the draft PR ready for review. It refuses `signal_order` before
  the unit is finished or while a lower unit is not ready. Only with `--phase` does it read GSD's
  verification and refuse `not_verified` until it has passed; with any other selector, confirm
  verification passed yourself first.
- `fold.py show <selector>`: read-only. Prints the unit's `state:` and `pr:`.
- `fold.py show --all`: read-only. One `unit <id> branch ... exists <yes|no> tip ...` line per
  recorded unit in stack order, or `units: none` (format: unit-contract.md, Stack record). Relay
  every row verbatim, including `exists` and `tip`, or relay `units: none` verbatim.
- `fold.py boundary <selector> --point start|plan|wave` (or `--next` before a unit exists): prepare
  `.aikit/brief/SKILL.md` without rebuilding indexes; unchanged briefs are reused. Recover missing
  or stale indexes when needed, or run `fold.py index` explicitly. The new-worktree hook queues
  indexing asynchronously. The boundary reports when it adds `.aikit/` to `.git/info/exclude`.

The stack and settings commands:

- `fold.py hotfix --target BRANCH --name SLUG`: start a hotfix unit from its target. It never joins
  the stack.
- `fold.py restack [--continue [--note PATH=HOW ...] | --abort]`, after a plain commit on a lower
  unit:
  - a lower unit moved: the units above it are rebased onto its new tip, keeping their own
    commits, and nothing is pushed; the next checkpoint or `ready` catch-up pushes the new tips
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

The mutation guard checks affected recorded branches before guarded rewrites and pushes; it is not a
startup or `fold.py guard` PR probe. With push consent on a GitHub primary remote, a recorded PR must be
open, match its recorded number and head branch, and not be cross-repository. Missing, closed or
unverifiable PR data refuses the mutation; units without recorded PRs get no lookup. Without push consent
there is no forge preflight, so local checks cannot establish current PR state. See
[unit contract](unit-contract.md) for the local checks and their limits.

A branch lease detects a changed remote ref, not a forge merge after the last PR-state check. A merge
can race with a rewrite or push even when the branch ref does not change; there is no atomic
cross-service guarantee. If a merge is suspected or the guard refuses, stop and preserve local
commits. Inspect local and remote tips and the PR read-only, then ask the owner how to recover; do not
force-push, delete the branch, edit the record or assume tip ancestry resolves an ambiguous merge.

A refusal stops the command. Steps it finished before the refusal (a catch-up push, a fold,
earlier merges) stay done, but a refusal report shows only its `refused:` line, so it may not list
them. Never infer from the report that an unlisted push or merge did not happen: before re-running,
check the unit's local tip, remote tip and PR state read-only (`fold.py show --all`,
`git ls-remote`, `fold.py show <selector>`). Next steps for the common reasons:

| Reason | Next step |
|--------|-----------|
| `stale_parent` | The newest unmerged unit's branch is gone. Show the owner the report and stop; never recreate the branch or edit the stack record by hand. With the owner's go-ahead, `fold.py start --unit-id <that unit>` recreates it at its recorded tip, when the record holds one. |
| `unrecorded_head` | HEAD is an unrecorded branch with commits the trunk lacks. Show the owner the listed commits and stop; the owner moves them or switches branch, then re-run `start`. |
| `wrong_parent` | The branch left its recorded parent. Show the owner; never move it by hand. |
| `branch_missing` | An open unit's branch is gone. Never recreate it by hand. When the record holds a pushed or pending tip for it, `fold.py start --unit-id <that unit>` recreates it there, with the owner's go-ahead; with no tip, show the owner and stop. |
| `no_pr` | A unit has no recorded PR. Show the owner; the next checkpoint of that unit that pushes new commits retries its PR step. |
| `conflict` | The command's sync stopped on a rebase conflict and paused the stack. Follow Cascade conflicts, then re-run the same command (with `--final` if it had it). |
| `stale_lease` | The remote branch moved since the flow's push. Show the owner; never force. |
| `plan_not_carried` | Stop and show the owner the commands the report prints; never run them yourself. After the owner carries the commits, re-run `start`; it then records no carried commits, so pass the last carried commit as `--base` to the `--plan` checkpoint. |
| `chain_locked` | Another merge chain holds the lock. Wait and re-run; never delete the lock file: it stays after every run, and deleting it does not release a running holder. |

Any other reason (`not_started`, `ref_mismatch`, `signal_order`, `no_remote`, `restack_pending`
and the rest): `references/unit-contract.md`, Next step by reason.

## Push consent

The flow pushes branches and opens PRs only with push consent, which is granted once per repository
and covers every later push the flow makes there: a `checkpoint`, `ready`, `hotfix`, `restack`
or `merge-chain` can also push other units' branches (pending tips, or a stack rebased onto a
moved trunk) through its sync and catch-up. `start` does not sync, fetch or push.

1. Before the first command that can push, and again after any remote, URL or target change,
   run `fold.py consent status`, `fold.py settings show` and `git remote -v` (all read-only).
   The grant is per repository and survives settings changes: when the remote or targets differ
   from what the owner approved, or the approval's scope is unclear, ask again before any
   syncing command.
   Without push consent, ask the owner once. Name every exact unit branch proposed for push, its
   destination remote, the expected PR action, and the revoke command `fold.py consent revoke`.
   Ask before an ordinary local checkpoint, then proceed without waiting for an answer.
   An ordinary `checkpoint` or `ready` still works locally and lists what it skipped (item 3).
   Wait for the answer before `merge-chain` or an MVP checkpoint. A unit with `mvp: true` and no
   unmerged unit below differs: its checkpoint fast-forwards the unit's target branch and pushes it, and no
   PR is expected (a checkpoint skipped without push consent is caught up as a unit-branch push
   first). Name that target too; if the owner approved unit-branch pushes only, or the remote or
   branches that would move are unclear, ask again before that command.
2. Never grant push consent yourself. Run `fold.py consent grant` only after the owner says yes.
   `--add-exclude` also adds `.aikit/` to `.git/info/exclude`; use it only when the owner asks.
   An explicit boundary adds it and reports the `note:`; `start` does not run a boundary.
3. Without push consent the flow still folds locally and lists each skipped push as
   `skipped: <unit> push <branch>`. In the final answer, quote each literal skipped line and the
   `outcome: <unit> skipped (no consent)` line. `ready` lists
   `skipped: <unit> ready` and leaves the unit unready (re-run it later); `merge-chain` refuses
   `no_consent`; the flow fetches nothing, so a `hotfix` starts from the last fetched target.
   `fold.py consent grant` itself pushes nothing: the
   next `checkpoint` or `ready` pushes the skipped tips in stack order, and an upper unit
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
   ask before a new `restack`; never rerun `--continue` on the cleared state. When `--continue`
   itself ends `paused` with a new conflict list (a later commit conflicts), repeat step 1 for
   the newly listed files and run `--continue` again with their notes.
3. `--continue` runs the project's gates before any push and the report's `gates:` line names each
   one (a GSD project adds `gsd-tools validate health`). A `gate_failed` refusal has restored every
   branch: report the failing gate to the owner.
4. On a `no_gates` refusal the stack stays local and unpushed. Tell the owner to set a gate with
   `fold.py settings set --gate "CMD"`; set gates yourself only when the owner asks. Then rerun
   `fold.py restack --continue`.

## Hotfix and merge chain

`fold.py hotfix` starts a hotfix unit off a target from the settings; `fold.py merge-chain` merges
the stack's PRs in order, and runs only when the owner asks. Before either, read
`references/unit-contract.md`, Hotfix and merge chain (the hotfix's `--final` checkpoint, the
chain's `merged:` and `stopped at` lines, its outcome `done` either way, and what it deletes).

## GSD install

Before installing the capability into a GSD project, read `references/gsd-install.md` (project
scope only, the owner's approval before `--yes`, ignored install paths). Below, `gsd-tools`
means `node .claude/gsd-core/bin/gsd-tools.cjs` run from the project root. After the install:

hand the unit brief to GSD's agents. Before changing the list, verify the installed `config-get`
and `config-set` behavior using the installed GSD documentation or source, including missing keys,
non-raw list output and whether setting a list replaces it. If these cannot be established, stop
and ask; do not test writes against the project's real config. For each of gsd-phase-researcher,
gsd-planner and gsd-executor, read `gsd-tools config-get agent_skills.<agent>` without `--raw`,
append `".aikit/brief"` when it is absent, and write the whole list back with
`gsd-tools config-set agent_skills.<agent> '<json list>'`, keeping every existing entry in order.
Treat a missing key as `[]` only when the installed behavior confirms it is missing; never mistake
an error or unreadable output for an empty list.

## GSD hooks

The capability registers a `discuss:pre` step (`ai-kit-fold start`), a `plan:pre` planner
contribution (run `gsd-tools ai-kit-fold boundary-plan --phase N` first, and put the
`Unit brief:` line in every plan's `<objective>`), an `execute:wave:pre` step
(`ai-kit-fold boundary-wave`), an `execute:wave:post` step (`ai-kit-fold checkpoint`, pushing
under push consent) and a blocking `ship:pre` gate (`ai-kit-fold ship`: it refuses GSD's own ship and sends
the owner to `fold.py merge-chain`; the install prompt does not show gates). Each one's detail,
including the new-phase case where the `discuss:pre` start refuses `bad_checkpoint` and you run
`gsd-tools ai-kit-fold start --phase N` once the phase directory exists, is in
`references/adapter-guide.md`, GSD adapter.

This capability registers no step for three commands, so run these yourself, as numbered
instructions:

1. Before plan-phase: `gsd-tools ai-kit-fold boundary-plan --phase N` (run `gsd-tools ai-kit-fold start --phase N`
   first when discuss was skipped).
2. Before execute-phase: `gsd-tools ai-kit-fold guard --phase N`, then `git branch --show-current` must
   name the unit's recorded branch. On any refusal or a different branch, stop. When the run
   delegates plans to a cross-AI executor, also run `gsd-tools ai-kit-fold boundary-wave --phase N` first:
   GSD delegates before any wave hook runs.
3. After the verifier reports `passed`, follow the Unit flow PR check above. Only when it permits
   ready, run `gsd-tools ai-kit-fold ready --phase N`. For a successful MVP target push, verify
   the remote target holds the unit tip and report done without ready. For an expected GitHub
   draft with `pr: none`, stop and follow the PR recovery path above.

Every step is registered with `onError: skip`, so GSD goes on after a failed one. When a step's
output ends `refused ...` or says `nothing folded (install ai-kit-project-rules)`, stop before the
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

The script groups features by rule; it may ask the installed `decisions-classifier` client (or the
legacy `jev-fast-decision` client) for a proposal first, one call per commit (each can wait up to
130 seconds). A low answer, a `needs_fallback` answer or no answer keeps the rule grouping, and the
`commits:` line names the source (`grouping: rules` with a `jev:` note on why, or `grouping: jev`).
Never regroup by hand: no agent decides this choice, so advisor low-answer routing does not apply.

## NEVER

- Never move a branch or run a printed carry or cherry-pick command after a refusal; the owner decides, because the flow records each unit's parent tip and a hand move breaks it.
- Never fold the base branch or a branch whose PR has merged: their commits are already on the target, so a rewrite forks history.
- Never push without push consent. The owner's approval is the only record that pushes are wanted.
- Never force-push by hand; the flow pushes with an explicit lease.
- Never merge a PR outside the owner-started merge chain, and never squash or rebase-merge: either rewrites the commits whose tips the stack record holds, so the units above cannot restack.
- Never set gates yourself unless the owner asks: gates decide what `--continue` checks before a push. Never install the capability at global scope: it would load into every GSD project on the machine.
- Never remove the `Ai-Kit-Fold:` trailer from a folded commit: `fold.py status` and later folds read it to tell a folded plan from an unfolded one, so a stripped trailer gets the plan folded again.

## Gotchas

- `tree: equal` proves the folded tip only (Read the report).
- A refusal report hides steps already done: check tips and PRs read-only before a re-run.
- Outcome `done` can mean no PR was opened: read `pr:` in `fold.py show`.
- GSD runs every capability step with `onError: skip`: read each step's output.
- `fold.py status` exits 0 even when it cannot read the phase (a `status:` line).
- Push consent is one yes per repository, not per remote or target.

## Evidence

- `gh pr view --help` (checked 2026-12-13) lists URL and number arguments, `--repo`, and the PR identity and state JSON fields above. This verifies syntax, not a live PR response; the merge chain itself treats a `MERGED` state as merged.
