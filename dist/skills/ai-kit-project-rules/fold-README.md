# ai-kit-commit-fold

Folds a finished GSD or superpowers plan's commits into one commit per logical feature. The skill
text is `references/fold.md`; the one policy every fold follows is `references/folding-policy.md`.

## Unit flow

On top of the fold, the skill runs the unit flow: `fold.py start` creates a unit's branch on the stack
top, `fold.py checkpoint` folds and pushes it (the first push opens a draft PR when the remote is on
github.com and `gh` is signed in), and `fold.py ready`
marks the PR ready after verification. Restack, hotfix, merge-chain, settings and push consent are
the same `fold.py` CLI; `fold.py show --all` lists every recorded unit, `restack` (and every
command that syncs first) also restacks the units above a lower unit that got a plain commit in a
local pass that pushes nothing, and `start` refuses `stale_parent` or `unrecorded_head` before
anything moves. Pushes need push consent, granted once per repository. The contract any planning
system can plug into is `references/unit-contract.md`; the GSD and superpowers adapters are in
`references/adapter-guide.md`.

## Files

- `references/fold.md`: how to run the fold, the unit flow, push consent, cascade conflicts and the GSD hooks.
- `fold.py boundary` (`--point start|plan|wave`): prepare or reuse the unit brief without rebuilding indexes. Recover missing or stale indexes when needed with `fold.py index` or the queued new-worktree job. `fold.py index` refreshes the codebase-memory-mcp index and the graphify graph; it also drops
  codebase-memory-mcp projects whose root under the checkout is gone, adds `.git/info/exclude`
  lines, writes `.graphifyignore` and `.planning/graphs/`, and exits 2 outside a git checkout.
- GSD hook points: `discuss:pre` step `ai-kit-fold start`, `plan:pre` planner contribution (`ai-kit-fold boundary-plan`), `execute:wave:pre` step `ai-kit-fold boundary-wave`, `execute:wave:post` step `ai-kit-fold checkpoint`, `ship:pre` gate `ai-kit-fold ship`. Each step command is a gsd-tools command family (`gsd-tools ai-kit-fold checkpoint --phase N --raw`), not a program on PATH; the module finds `fold.py` in the host skills dirs, then in the project's `.claude/skills`, `.agents/skills` and `skills/`.
- `references/unit-contract.md`, `references/adapter-guide.md`: the neutral unit contract and the adapters.
- `scripts/`: the engine (`fold.py` entry point, `fold_engine.py`, `fold_adapters.py`, `fold_group.py`,
  `secret_shapes.py`) and the unit flow (`flow_*.py`).
- `references/folding-policy.md`: the policy text; each rule is pinned by a doc-contract check in the ai-kit repository's `tests/test_arch.py`.
- `gsd/ai-kit-commit-fold/`: the GSD capability bundle (`capability.json`, `ai-kit-fold.cjs`).

## Tests

In the ai-kit repository: `tests/test_ai_kit_commit_fold*.py` and `tests/test_flow_*.py`.
`tests/test_ai_kit_commit_fold_e2e.py` runs the capability
through the checkout's project-local gsd-core in a temp fixture project.

