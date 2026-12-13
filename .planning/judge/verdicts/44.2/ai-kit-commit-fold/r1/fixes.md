# Loop 44.2 round 1 fixes: ai-kit-commit-fold

Round 1 was below A (referee-one A 96.0 with 2 high; native A 91.2 with 0 high), so every finding is
fixed before round 2 (D-03).

referee-one:
- D8-1 (high, SKILL.md:260): merge-chain deletes the remote branch, the local branch only when the
  target holds it and no other worktree has it (`kept local ...`), and only the recorded backup tags;
  unrecorded tags are listed and the owner asked. File: SKILL.md.
- D8-2 (high, SKILL.md:337): Read the report now says `tree: equal` proves the folded tip only, to say
  so when relaying and to build each folded commit before calling the history buildable. File: SKILL.md.
- D7-1 (medium, evals.json:6): the casual fold eval states there is no remote and asserts the no-PR
  check; new eval `edge-pr-state-unknown` (gh signed out: ask before folding); SKILL.md says a branch
  with no remote copy has no PR and an uncheckable PR state means ask.

native:
- D1-1 (low): the `start` bullet keeps what the agent acts on; per-state detail stays in
  unit-contract.md.
- D3-1 (low): the gates and global-scope NEVER items carry their reasons.
- D4-1 (low): the description names the stacked-PR unit flow and stacked PRs.
- D5-1 (medium): GSD install steps 1-2 moved to the new references/gsd-install.md (the brief hand-off
  step stays in SKILL.md, pinned by test_ai_kit_commit_fold_e2e); the hook-by-hook detail is one
  paragraph pointing to adapter-guide.md, which now holds the new-phase `discuss:pre` case.
- D7-1 (medium): make-fold-repo.sh gains a `unit` kind (local bare remote, main pushed); the push and
  show-all evals run on it (test added). The restack, conflict and merge-chain evals stay on stated
  reports: building a paused restack or a PR stack needs a forge.
- D7-2 (low): trigger queries are 10 and 10, with casual positives.
- D8-1 (medium): Choose the task step 2 covers a never-recorded unit in a unit-flow repository; step 3
  is only for repositories without the unit flow.
- D8-2 (medium): Cascade conflicts step 2 covers a `--continue` that pauses again.
- D8-3 (medium): Push consent step 1 says ask once, then go on; wait only before merge-chain or an MVP
  checkpoint.
