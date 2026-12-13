<!-- ai-kit:playbook sha256=a26d7105e6c283f8e546a3f6f153085d66cf486f283f54f3ac33b52bfb2431d4 -->
# Milestone close

Carry every open item into a todo or the backlog, then relocate planning files
only after a reviewed dry run. Fail the close when an item lives only in a
review note. A quota figure here is the personal verified cap only.

Helpers (`playbooks_lifecycle.py`) inventory, classify and scan. They never
move, commit, tag, delete or push. The parent performs those steps only after
the operator accepts a fresh recheck.

## 1. Re-read the current verdict

1. Open the current verdict and the current summaries. Do not reuse an older
   copy from memory.
2. If either file is missing, stop and record the close as unresolved.
3. Quote only the verdict state you just read. A stale verdict does not close.

## 2. Inventory open items

Collect items from plans, verdicts, reviews, todos and the backlog.

1. Give each item a theme, a size, its dependencies and the actor who must act.
2. Run `playbooks_lifecycle.py group <items.json>` to draft one inputs file.
3. An item whose only home is a review is unresolved. `close_blocked` true fails
   the close until that item is routed to a todo or the backlog.
4. Keep unresolved cross-references. Do not drop an item because its link target
   is missing. Mark the reference unresolved and carry the item.

## 3. Write the inputs file

1. Group by theme. Under each theme list size, dependencies and owner.
2. Review the file against the inventory. A missing item fails the close.
3. This file is the handoff. Do not leave items only in review notes.

## 4. Dry-run the relocation

Include tracked and non-ignored untracked files. Ignored planning files are outside
the Git inventory and must be reviewed separately. Do not write external config.

1. Run `playbooks_lifecycle.py inventory <root> <moves.json>`.
2. Read every move (`source`, `destination`, `collision`) and every reference
   the inventory found. The scope line says what was inspected. It is not a
   completeness claim.
3. Stop when `unresolved` is non-empty, a destination collides, or a reference
   sits outside the inspected scope.
4. Review the inventory with the owner before any write.

## 5. Apply in one commit

Only after explicit permission and a fresh inventory that still matches:

1. Move the files and rewrite every listed reference in the same change.
2. Commit that change atomically. Do not split the move from the repoint.
3. If the fresh inventory differs from the reviewed one, stop and review again.
4. Do not write host config, user config or another worktree.

## 6. Classify branches

See `worktree-closed.md` for the branch decision, the local backup tag and the
pre-push scan. Milestone close uses that procedure before any branch is removed
and before any push. A branch that is useful, conflicting or ambiguous stays.

## 7. Hand off

The parent CLI owns the commit, the tag and the push. This playbook's job ends
when the inputs file, the inventory and the branch classes are reviewed.
