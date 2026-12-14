# Quick task: runnable CI proposals

## Scope

Own only `skills/ai-kit-project-rules/scripts/area_ci.py`, its `assets/area-ci/ci.mk` and `ci.md`, `TestProposals` in `tests/test_project_rules_area_ci.py`, and this plan. Do not change Git state, distribution files, the CI runner, or `areas.py`.

## Steps

1. Inspect existing proposal generation, ownership checks, assets, and proposal tests.
2. Add failing tests for GitHub and GitLab runnable proposals, pinned checkout, permissions, preservation, and idempotence.
3. Implement dedicated hash-managed CI files and the shared `make test-ci` target, reporting pending GitLab inclusion and relevant requirements and limits.
4. Run the requested test module and scoped Ruff; report results and any integration limitations.
