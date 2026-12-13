# Judge finding fixes

- **D5-1:** Repointed the adapter PR checks and unit-contract refusal-table references to the existing `fold.md#unit-flow` and `fold.md#read-the-report` sections. `tests.test_flow_docs` checks the anchors and preserves the MVP and draft-PR guidance.
- **D8-1:** The preview identifier hashes the proposals, including paths, content and original hashes, along with checks, unresolved items and the ownership-manifest hash. Apply requires `--consent --approved-sha256` matching the reviewed preview, recomputes it before applying, and preflights destinations and manifest for drift before writing. `tests.test_project_rules_areas` covers missing and stale identifiers, a fresh approved apply, manifest drift and changed destinations. The area workflow documents the preview, approval and refusal process; an I/O failure can still leave a partial apply.
- **D8-2:** Explicit `true` and `false` retain their confirmed behavior; missing or other values render unverified guidance without GSD settings. `tests.test_project_rules_policy` and `tests.test_project_rules_generated_cli` cover the states and an empty-facts preview. The current confirmed-GSD `AGENTS.md` generated block matches the rendered bytes.

Verification: `python3 tools/run_unittest_parallel.py tests.test_project_rules_policy tests.test_flow_docs tests.test_project_rules_generated_cli` passed (3 modules, 63 tests).

All three findings are corrected in the same commit as this record. The judge digest is stale by design until the next loop.
