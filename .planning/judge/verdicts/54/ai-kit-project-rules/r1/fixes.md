# Round 1 fixes

- D7-1: Added a confirmed-GSD agent eval for both proposals, ADR drift refusal, preservation and no capability install. `tests.test_skill_evals_shape` passes; the agent eval was not run.
- D8-1: The proposed ADR makes push conditional and routes PR and MVP outcomes through the canonical unit flow. The CLI regression failed before the wording change and passes after it.
- D8-2: CLI regression checks preview, apply and audit for mixed line endings, intact CRLF blocks and edited CRLF blocks; the focused suite passes.
- D8-3: The skill now requires checking `adr.status`, identifies `adr.text` as a candidate on drift and reports refusal to publish the link while preserving the existing ADR.

Evidence: `python3 tools/run_unittest_parallel.py tests.test_project_rules_generated tests.test_project_rules_generated_cli tests.test_skill_evals_shape` passed all three modules. Targeted Ruff checked the changed Python files. The skill digest is stale by design until its next judge loop.

Logical commit subject: `Publish the commit folding ADR and its AGENTS link through project rules`

Commit lookup: `git log --format='%H %s' -- .planning/judge/verdicts/54/ai-kit-project-rules/r1/fixes.md`.
