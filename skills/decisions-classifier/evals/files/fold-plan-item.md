# Fold-plan item (synthetic, for the edge-old-copy eval)

- Finding F-fold: `fold.py plan` lists the commit "docs: update README" twice when the branch
  has a merge commit from main in its history.
- Reproduction: on a test branch with one merge from main, `fold.py plan` printed the same
  commit subject under two groups; `git log --oneline` shows that subject once.
- Pass history: the fold-plan unit tests pass; none of them builds a branch with a merge
  commit.
- No code, logs or secrets are included here.
