# Loop 44.3 round 1 fixes: ai-kit-commit-fold

The three high findings are fixed without another judge round. The recorded skill digest is stale by design until its next loop. This record belongs with the fixes in the same future commit; no commit was made in this run.

- D8-1: `SKILL.md` now says re-discuss can reuse or recover its own branch without syncing, fetching or pushing other units; `show` inspects and checkpoint or ready catches up under consent. `flow_unit.py` `_start` confirms the local-only behavior.
- D8-2: `references/adapter-guide.md` and `README.md` describe boundaries as preparing or reusing the brief without rebuilding indexes, with explicit `fold.py index` or the queued worktree job for recovery. `flow_boundary.py` `boundary` confirms this.
- D8-3: The GSD, superpowers and third-system handoffs route ready through the Unit flow PR check. A successful MVP target push requires remote-target verification and no ready; an expected GitHub draft with `pr: none` stops for the existing recovery path. The unit contract's signal also points to that check. The existing branch and consent guards remain intact.
- D7-1: The restack eval requires checkpoint or ready catch-up of eligible pending tips, and an intervening start that leaves pending pushes untouched; catch-up never makes a unit's first push.
- D8-4: The unit contract lists the actual reuse identity keys and intact-content requirement; index refresh alone does not invalidate a brief, so a file-name-only brief needs a direct index query or source read.
- D2-1: The task selector routes GSD setup and explicit unit operations before choosing a fold route.
- D1-1: Removed the body sentence duplicating the unchanged scope in the frontmatter.

Pins: `tests/test_flow_docs.py` checks the changed start, boundary, identity, ready handoffs, safeguard, routing and eval guidance. Existing implementation tests cover local-only start and boundary behavior.
