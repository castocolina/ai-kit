# Loop 44.1 round 2 fixes: ai-kit-commit-fold

Five high findings (referee-one; referee-three had none): the next-round fix, before round 3.
Fix scope note: D8-5 sits in `references/adapter-guide.md`, the skill's own reference text (not code).

- D8-1 (high, SKILL.md:140): the push-consent question now also names the MVP fast path: a unit with `mvp: true` and
  no unmerged unit below fast-forwards and pushes its target with no PR; with consent for unit-branch pushes only,
  the agent asks again before that checkpoint. File: `skills/ai-kit-commit-fold/SKILL.md`.
- D8-2 (high, SKILL.md:76): `checkpoint` now says `--unit` and `--unit-id` require the checkpoint file (a file, not
  `-`, when `--unit -` reads stdin), checked before the call because the sync may push pending units first.
  File: `skills/ai-kit-commit-fold/SKILL.md`.
- D8-3 (high, SKILL.md:68): `start` on a merged or non-reusable unit now says the unit is not checked out or
  recreated, but the sync and push catch-up that run first may have moved other units; `fold.py show` is the
  look-only command, and the agent checks the branch and report before writing. File:
  `skills/ai-kit-commit-fold/SKILL.md`.
- D8-4 (high, SKILL.md:181): the GSD install step no longer says to commit `.gsd/capabilities/ai-kit-commit-fold/`
  and `.gsd-capabilities.json`; it follows the repository's ignore rules (ai-kit keeps both local), never
  force-adds them, and each fresh clone repeats `--yes` after the owner approves. File:
  `skills/ai-kit-commit-fold/SKILL.md`.
- D8-5 (high, references/adapter-guide.md:44): the `start` bullet now says this capability registers no `plan:pre`
  step, only the planner contribution, so the orchestrator calls `start`; before adding a `plan:pre` step, read
  the installed GSD's plan-phase workflow. The same file's guard sentence now says "an ancestor of its branch"
  (the round 1 D8-1 correction, swept). File: `skills/ai-kit-commit-fold/references/adapter-guide.md`.
