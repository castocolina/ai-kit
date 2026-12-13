# Loop 44.2 round 3 fixes: ai-kit-commit-fold

Round 3 is the cap (D-03) and was below A (referee-one B 85.6 with 3 high; native A 92.0 with 0 high).
The three highs (3 or fewer) are fixed under the AGENTS.md fix-and-continue rule, with no further judge
round; the skill's digest is stale by design until its next loop. The mediums and lows stay open as
owner items (44.2-04-SUMMARY.md). The first fix commit (b6c99da) said "two highs": it missed D8-2, which
the second fix commit covers.

- referee-one D6-1 (high, SKILL.md:39): the branch and merged-PR preflight now covers every standalone
  fold, `fold.py fold` included: read the checkpoint's `ref`, `base`, `tip` and `merged_refs` first, and
  stop and ask when a published branch's merge state cannot be established. File: SKILL.md. Commit b6c99da.
- referee-one D8-1 (high, SKILL.md:143): an MVP unit whose checkpoint fast-forwarded and pushed its
  target expects no PR: check the remote target holds the unit tip and report it done, with no `ready`;
  the next sync records it merged (flow_git.merged_on_remote: its tip is an ancestor of the remote
  target) and a later merge-chain only cleans up its branch and tags (flow_merge._resume_cleanup). The
  missing-PR stop applies otherwise, MVP's draft-PR fallback included. Lifecycle step 6 says so.
  File: SKILL.md. Commits b6c99da and the second fix commit (wording tied to the code).
- referee-one D8-2 (high, references/unit-contract.md:210): `--until` caps the merges, not the checks:
  flow_merge._chain checks every unmerged stacked unit's PR (`no_pr`) and base (`base_mismatch`) before
  any merge, so an upper unit with no PR stops a limited chain before anything merges (worked example
  added), and after each merge the next unit's PR, the first above the cutoff included, is retargeted
  to the target. The merge-chain eval's expected output says so. Files: references/unit-contract.md,
  evals/evals.json. Second fix commit.

## Post-record commits

Every commit that touched `skills/ai-kit-commit-fold/` after the commit this round judged (4cd6928), named for the judged-digest check (closing fix, 2026-12-02):

- b6c99da: D8-1 and D8-3 above (first fix commit).
- 536b025: D8-2 above (the merge-chain `--until` checks; second fix commit).
- Closing-gate fix in this commit (44.2-12 task 1b): `references/gsd-install.md` now says a request to install, even one that says to run it for real, is not the yes that follows the aborted run's disclosure. The precise-install-gsd-hook eval treated "run the install for real" as that yes and ran `--yes` in the same turn. Pinned by `tests/test_ai_kit_commit_fold.py` `test_install_yes_is_not_an_upfront_request`. Digest stale by design until the next loop.
