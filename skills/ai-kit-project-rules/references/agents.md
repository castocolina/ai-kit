# Instruction-file assessment

Use the root skill's trust gate, then `python3 <skill>/ai-kit-project-rules.py check agents <repo>` and `python3 <skill>/ai-kit-project-rules.py remediate agents <repo>`. Both report only; `remediate` omits `links`, so retain the check result. Findings are ai-kit's house conventions, not universal requirements.

## Interpret the evidence

- The checker prefers root `AGENTS.md`, falling back to `CLAUDE.md`; it reads at most 20 distinct same-repository relative links one hop from the root, excluding fenced links. A rule two links deep is invisible. Link findings include images; anchors and queries are stripped. Signals inside code fences can still count as rule evidence.
- `workflow` omits present rules. `not_applicable` with `unverified: true` is not proof of compliance: report its reason. In particular, the GSD identity probe is skipped unless explicitly trusted; see the root trust gate. `remediate` puts these cases in `notices`, not the proposed edits.
- Matching uses literal substrings, not semantic understanding. A short signal can match unrelated text. Inspect the actual matching lines before claiming compliance. For missing or near-miss entries, use their `signals` and `matched_signals`; the current rule table is `../ai_kit_project_rules_agents/rules.py`.
- If all applicable rules are missing, verify the intended root before proposing a new file. A check error or unreadable file is not a clean result.

## Approved remediation

Report findings inline on check-only requests. For a requested fix, present missing entries, each near-miss with its matched evidence, and broken links; get approval for the actual changes. Never insert unverified conditions. Confirm near-misses individually; in unattended work leave them unresolved unless already authorized.

Before editing, preserve the original bytes of every affected root or directly linked file, including dirty, ignored and untracked files; protect against changes since review. If the optional `agent-md-refactor` skill is available, use the host's native skill mechanism once for the approved whole-file pass, with the ordered approved clauses and preservation requirements. Otherwise offer direct edits; do not search host directories or assume an executable interface. Keep unrelated content and links intact.

Rules marked `verbatim` require the exact supplied text. For other rules retain enough literal signals to satisfy the checker: all of a short flat list, at least half of a flat list of three or more, one from each nested group, or one for each installed tool in a tool-pair list. The parallel-test rule also requires reviewing hardcoded worker counts in directly linked files; preserve the returned stack-specific wording and report unverified stacks.

Review every changed file against its original, restore unrelated changes only with appropriate authorization, and rerun `check agents`. Verify accepted findings and links, inspect actual signal context, and report declined, unresolved and unverified items. A successful text match alone is not a live test of the rule.
