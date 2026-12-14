---
phase: 46-area-runbooks
requirements: [RULE-25, RULE-34]
type: execute
---

# Project-local testing inventory plan

**Goal:** Make the generated testing tools agree on project files without scanning dependency trees or hiding real changes.

**References:** `.planning/phases/46-area-runbooks/46-CONTEXT.md`, `46-01-PLAN.md` task 2, and `.planning/REQUIREMENTS.md` RULE-25/34.

## Tasks

1. **Pin the failure in real Git fixtures.** Extend `tests/test_project_rules_area_testing.py`: install the actual proposed scripts into isolated Python and Node repositories and invoke `check-tests` on staged changes and a real base-to-tip push range. Include ignored and untracked `.venv`/`node_modules` containing tests, source and unsupported-stack files; tracked source and tests inside similarly named directories; ignored and untracked first-party source outside tooling; tracked and untracked symlinks to outside trees; staged and unstaged changes; and docs-only changes. Assert selected modules and exit codes, not just proposal text. Show the relevant tests fail before fixing the implementation.

2. **Use one conservative inventory.** Modify `skills/ai-kit-project-rules/assets/area-testing/selector.py` and `scripts/area_testing.py` so graph construction, test discovery, the generated runner, unsupported-stack checks and Git dirt guards use the same project-local classification. Prune ignored or untracked dependency/tooling trees, but retain tracked paths even below those names; do not follow directory or file symlinks. Keep first-party ignored/untracked source and tracked worktree/index differences as dirt that forces full selection. Failure to obtain or classify Git state must fail closed, not look like an empty tree. Preserve existing non-Git behavior only where it remains conservative. Include any new shared asset in the generated proposals and its installed imports.

3. **Prove conservative execution.** In the installed-script fixtures, assert a mapped staged or pushed component selects its tests and reverse dependents, not unrelated tests, despite dependency trees; tracked unsupported source still forces full selection, but dependency contents do not. Assert first-party dirt, missing or invalid Git state, shared/unmapped changes, unresolved imports, deletion/rename and ambiguous ranges cannot yield a successful zero-test fallback. Full selection with no discoverable suite must fail visibly, rather than pass as an empty suite; an actual empty diff and docs-only diff remain distinct. Exercise the project's actual doc-check entry point for a docs-only diff and prove test modules do not run. Preserve test failure exit codes and existing runner/tier behavior.

4. **Regenerate and verify.** Run the focused area-testing module through `tools/run_unittest_parallel.py`, then regenerate committed distribution with `python3 tools/build_dist.py` and run `make dist-check` and `make test`. Run each test with an owned temporary directory and cleanup; check free space before the full suite, do not run full suites concurrently, and verify scratch removal. Inspect generated distribution and final diff, preserve unrelated work, and report any failing or unavailable gate rather than claiming completion. If a materially updated `SKILL.md` is necessary, apply the repository's skill-judge protocol; otherwise avoid unrelated skill changes.
