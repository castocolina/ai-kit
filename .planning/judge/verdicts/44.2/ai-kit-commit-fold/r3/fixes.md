# Loop 44.2 round 3 fixes: ai-kit-commit-fold

Round 3 is the cap (D-03) and was below A (referee-one B 85.6 with 2 high; native A 92.0 with 0 high).
The two highs (3 or fewer) are fixed under the AGENTS.md fix-and-continue rule, with no further judge
round; the skill's digest is stale by design until its next loop. The mediums and lows stay open as
owner items (44.2-04-SUMMARY.md).

- referee-one D6-1 (high, SKILL.md:39): the branch and merged-PR preflight now covers every standalone
  fold, `fold.py fold` included: read the checkpoint's `ref`, `base`, `tip` and `merged_refs` first, and
  stop and ask when a published branch's merge state cannot be established. File: SKILL.md.
- referee-one D8-1 (high, SKILL.md:143): an MVP unit whose checkpoint fast-forwarded and pushed its
  target expects no PR: check the remote target holds the unit tip and report it done, with no `ready`
  and no merge chain; the missing-PR stop applies otherwise, MVP's draft-PR fallback included.
  Lifecycle step 6 says so. File: SKILL.md.
