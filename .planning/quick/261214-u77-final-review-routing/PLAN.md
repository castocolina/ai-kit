# Quick plan: final-review routing

1. Extend the existing description test to cover completing an active Superpowers run after final review and distinguish standalone folding.
2. Update only the `ai-kit-spec-execute` frontmatter description, preserving existing routing boundaries and the description limit.
3. Replay finding: fold-step prose led the live replay to look for nonexistent `ai-kit-project-rules/references/end-of-unit.md`; the playbook is under `assets/playbooks/`.
4. Pin the sibling skill paths in the router test, then clarify fold-step's path resolution and the counts and untracked commands without changing its executable block.
5. Run the relevant tests with `tools/run_unittest_parallel.py` and verify the scoped changes.
6. Apply the single native judge's three HIGH fixes: link the pre-checkpoint consent check to `../../ai-kit-project-rules/references/fold.md#push-consent`; link both refusal call sites to `../../ai-kit-project-rules/references/fold.md#read-the-report`; and align restored no-pin round routing with the ordered Step 3 table, retaining pinned and session exceptions and Claude Code's native bump. Update `references/state-management.md` and test a restored no-pin round resolving native on Claude Code.
7. Address D8-2 by rejecting whitespace-only external key, runtime and model before appending scalars, while retaining permitted empty native session fields; add a malformed-input test. Leave D1-1, D5-1 and D7-1 open as suggestions and keep the trigger corpus unchanged.
8. Record the judge fixes and focused verification without treating the deliberately stale verdict as a new gate.
