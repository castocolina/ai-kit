# Adapter guide

Read this to run a unit by hand without its orchestrator (the inline superpowers order and
`FOLD_BASE`), to check the GSD hook order, or to wire a planning system other than GSD or
superpowers to the unit flow.

An adapter connects one planning system to the unit flow. It maps the system's own units and
finished steps onto the neutral contract in `unit-contract.md`. Two adapters ship with
ai-kit: GSD and superpowers. A third system uses the same two inputs (`--unit` and
`--checkpoint`).

## GSD adapter

Mapping: a GSD phase is one unit, with id `phase-NN` (for example `phase-07`); each finished plan
of the phase is one checkpoint. The unit is finished once every plan of the phase has its
SUMMARY.md.

The capability registers these hook points (GSD 1.22.0 checked, 2026-12-01; the capability
declares `gsd >=1.6.0`):

1. `discuss:pre` step: `ai-kit-fold start --phase N`. It creates the unit's branch on the
   stack top and checks it out before the phase's first commit. Phase-directory commits made
   only locally before it stay on the unit branch (`unit-contract.md`, "Start and local
   planning commits"). GSD runs this hook before it creates a missing phase directory, so for a
   new phase the step prints `flow start: refused: bad_checkpoint: phase dir not found ...`:
   run `gsd-tools ai-kit-fold start --phase N` yourself once the directory exists, before its
   first commit. Before `fold.py start`, the command module runs
   `gsd-tools worktree set-baseref` when `config-get workflow.use_worktrees --raw` prints `true`,
   so executor worktrees fork from the live HEAD; it runs even when `start` then refuses. `start`
   selects or reuses the local branch under the existing guards; brief preparation is deferred to
   the planning or first wave boundary.
2. `execute:wave:post` step: `ai-kit-fold checkpoint --phase N`. After each wave it folds the
   finished plans and pushes the unit branch. A phase nobody started (discussed before this hook
   was installed) is started here when HEAD is on its branch; otherwise it refuses `not_started`.
3. `ship:pre` gate (blocking): `ai-kit-fold ship`. It always refuses GSD's own ship. It
   refuses `not_ready` until the unit's state is `ready` or `merged`, then `ship_redirect`, which
   tells the owner to run `fold.py merge-chain`. The gate reads the state with `fold.py show`;
   when `fold.py` is missing or `show` fails it also says `not_ready`. The install prompt does
   not show gates, so this gate is named here and in [GSD hooks](fold.md#gsd-hooks).
4. `execute:wave:pre` step: `ai-kit-fold boundary-wave --phase N`. It runs the unit boundary
   to prepare or reuse the brief without rebuilding indexes before the first execution wave; it
   skips once wave 1 is finished. Recover missing or stale indexes when needed with `fold.py index`
   or the queued new-worktree job.
5. `plan:pre` contribution into `planner`: text the planner acts on. It tells the planner to run
   `gsd-tools ai-kit-fold boundary-plan --phase N` first.

A step's `ref.command` (`ai-kit-fold checkpoint`) is a gsd-tools command family, not a program on
PATH: GSD's step dispatch runs it as `gsd-tools ai-kit-fold checkpoint --phase N --raw`. Checking
PATH for `ai-kit-fold` finds nothing and skips the fold. The command module looks for `fold.py`
in the host skills dirs first, then in the project's `.claude/skills`, `.agents/skills` and
`skills/` (ai-kit's own checkout). When it finds none it prints
`outcome: phase-N nothing folded (install ai-kit-project-rules) (inline)` and exits 1; every step
is registered with `onError: skip`, so GSD goes on: look for that line in the step output.

The capability registers no step for three commands, so the orchestrator runs them itself as
numbered instructions ([GSD hooks](fold.md#gsd-hooks)):

- `gsd-tools ai-kit-fold boundary-plan --phase N` before plan-phase, and
  `gsd-tools ai-kit-fold start --phase N` first when discuss was skipped. GSD 1.22.0 would
  dispatch a `plan:pre` command step (its `plan-phase` workflow runs every active `ref.command`
  there); this capability registers only the planner contribution of item 5.
- `gsd-tools ai-kit-fold guard --phase N` before execute-phase, then `git branch --show-current`
  must name the unit's branch; with a cross-AI executor, also `boundary-wave` first, because GSD
  delegates before any wave hook runs. The capability registers no gate for the guard. The guard
  refuses `wrong_parent` when the unit's recorded parent tip is not an ancestor of its branch.
- After the verifier reports `passed`, follow the [Unit flow PR check](fold.md#unit-flow) before
  `gsd-tools ai-kit-fold ready --phase N`: verify the remote target and report done without ready
  after a successful MVP target push; for an expected GitHub draft with `pr: none`, stop and follow
  the PR recovery path. In GSD 1.22.0's execute-phase path, the post-verify hook point runs before
  `VERIFICATION.md` is written, so the ready signal cannot be read there.

The GSD adapter never writes `git.base_branch`. The plain `gsd` and `superpowers` forms read it
when it is set; the unit flow uses the unit's target instead.

## Superpowers adapter

Mapping: a superpowers plan is one unit, with one checkpoint at its end. The checkpoint's
`--base` is the commit before the plan's first task, so the fold covers only this plan's
commits.

The `ai-kit-spec-execute-superpowers` skill runs these commands, in this order:

1. Step 1, before the first task: `fold.py start --plan <plan file>`, then
   `fold.py boundary --plan <plan file> --point wave` (a boundary failure never stops the plan).
   The unit's branch is created on the stack top and checked out, or reused when it already sits
   there. The local-only commits that touch the plan file or the spec on its `**Spec:**` line stay
   on the unit branch, below the fold range; `plan_not_carried` names the commands for the owner
   to run; stop and show them. The wave boundary prepares the brief. `FOLD_BASE` is HEAD after
   `start`.
2. Step 5, after the code review passed for HEAD's tree:
   `fold.py checkpoint --plan <plan file> --base "$FOLD_BASE" --final`. The flow report is
   relayed verbatim. A refusal leaves earlier steps (a catch-up push) done.
3. After that checkpoint, follow the [Unit flow PR check](fold.md#unit-flow) before
   `fold.py ready --plan <plan file>`: a successful MVP target push needs remote-target
   verification and no ready; an expected GitHub draft with `pr: none` needs the PR recovery path.

When Step 1's `start` was refused `no_remote` or `no_trunk` and the user chose to go on
(`UNIT_FLOW=0`), Step 5 folds with `fold.py superpowers --plan <plan file> --base "$FOLD_BASE"`
and runs no `ready`; nothing is pushed.

The finishing step's merge, push and PR options are not used for a unit. A plan run inline,
without that skill, follows the same commands: `start` and the wave boundary, the checkpoint
with `--base` and `--final` once its review passed, then the same PR check before `ready`.

Planning commits: superpowers' brainstorming and writing-plans skills commit the spec and the
plan before Step 1, and ai-kit owns no hook in them. `start` carries those local-only commits
onto the unit branch, so the PR holds them and `FOLD_BASE` (HEAD after `start`) sits above them:
each local-only commit that touches the plan file or the spec named on the plan's `**Spec:**`
line, even when the spec was committed on its own. Other local-only commits stay off the unit.

## Adding a third system

A system that is not GSD or superpowers needs no change to the flow's code:

1. Write the unit JSON (`--unit FILE`) with the required keys and any optional ones from
   `unit-contract.md`.
2. Call `fold.py start --unit FILE` before the unit's first commit.
3. For each finished checkpoint, call `fold.py checkpoint --unit FILE --checkpoint CP.json`.
   Pass `--final` on the unit's last checkpoint.
4. On the system's verification signal, follow the [Unit flow PR check](fold.md#unit-flow) before
   `fold.py ready --unit FILE`: verify a successful MVP target push and report done without ready;
   for an expected GitHub draft with `pr: none`, stop and follow the PR recovery path.

The checkpoint file's keys are in `unit-contract.md` (Checkpoint JSON). The flow prints one
report per call and exits with the codes in `unit-contract.md`.
