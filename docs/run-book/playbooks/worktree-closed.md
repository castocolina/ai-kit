<!-- ai-kit:playbook sha256=d1e7a594e78c59c64812aca8723dd760767d5ba92f036bb8e61e779adf054681 -->
# Worktree closed

Decide each branch from git content, keep what is not proven, and scan the
outgoing range before any push. The helper classifies and scans. It does not
tag, delete, fetch or push. A quota figure here is the personal verified cap
only.

`playbooks_lifecycle.py classify <repo> <base> <branch>` uses `git merge-base
--is-ancestor`, `git cherry` and `git merge-tree`. Patch equivalence is
evidence, not permission to delete.

## 1. Classify each branch

1. Run classify against the integration base.
2. `merged` means the branch tip is a hash ancestor of the base.
3. `superseded` means merge-tree's result tree equals the base. Cherry counts are
   additional evidence, not an authorization. The branch is not hash-merged. Keep it until
   an authorized decision says otherwise.
4. `useful` (divergent) and `conflict` stay. Any git error is `unknown` and stays.
5. `checked-out` refuses deletion, including a force delete.
6. A fixture classification is not a live branch decision.

## 2. Backup tag before deletion

Deletion is allowed only when the operator has decided, the worktree is clean,
and the branch is not checked out. The helper never deletes.

1. If the class is `merged` (hash ancestor), deletion still needs that decision
   and a clean checkout check. Recheck both immediately before the delete.
2. If the class is anything else, create a local tag at the exact tip first.
3. Verify the tag resolves to that same tip. If it does not, stop. Do not delete.
4. Never force-delete a checked-out ref. Never delete an `unknown`, `conflict`
   or `useful` branch from this playbook's default path.

## 3. Scan before push

The parent push path must run this check and honor a block. The scan finds
known secret shapes and home paths. It does not find every secret.

1. Run `playbooks_lifecycle.py scan <repo> <base> <tip>` on the exact range that
   would be pushed, including intermediate commits.
2. `clear` false blocks the push. Findings name a category and a safe path. Unsafe locations are reported
   only by digest; matched text is never included.
3. No upstream, a missing range, a binary blob, a sensitive filename or an
   unreadable object is a block, not a pass.
4. Do not scan the working tree instead of the range. Do not fetch or push
   from the helper.
5. When the scan is clear, the parent may push by its existing consent path.
   This playbook does not push.

## 4. Hand off

Report each branch class, whether a local tag was verified, and whether the
outgoing scan was clear. The parent owns the delete and the push. Refuse both
when this procedure did not finish.
