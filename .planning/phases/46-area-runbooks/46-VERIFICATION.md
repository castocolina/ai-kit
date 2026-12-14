---
phase: 46-area-runbooks
verified: 2026-12-13
status: gaps_found
---

# Phase 46 goal-backward verification

**Target:** `4e5ff04`. **Result:** area proposals and historical fixture runs exist, but proposals are not equivalent to working setup in every target project.

## Evidence by outcome

- **Python/Node setup (RULE-05, RULE-07, RULE-08):** `scripts/area_setup.py` proposes Makefile and package-manager changes. `.planning/phases/45-project-rules/45-INTEGRATION.md` records earlier scratch Python and Node projects running `make validate` and `make test`, including deliberate failure checks. Repeat against this target and check pnpm lockfile preservation, recipe/alias limits and declared `check-*` hook reporting.
- **Selection and concurrency (RULE-25, RULE-34):** `scripts/area_testing.py` generates a selector and concurrency template. `references/area-workflow.md` explicitly says the concurrency template is skipped and smart selection still needs host-led integration with the existing runner, hooks and CI. Therefore the required working selection across architecture, real end-to-end and CI, and actual shared-state test for API/multi-user projects, are not established by proposal generation. `tests/test_project_rules_area_testing.py` contains selector and generated-runner cases; they were not run here.
- **CI, README and containers (RULE-09, RULE-16):** the area workflow describes bounded GitLab include inspection, routes to installed README/diagram/refactor skills, and leaves missing runtime capabilities unresolved. Check actual handoffs and capability-specific runbooks against observed Docker, Podman or Apple Container behavior; fixture capability flags alone are not live proof.
- **Dogfood:** `AGENTS.md`, `README.md` and `docs/adr/project-rules.md` record the merged approach. The earlier integration record documents unresolved audit classification and architecture-checker limitations; its parity follow-up is historical and must be assessed against current output. GSD-only findings were unverified when its identity probe was skipped.
- **JDG-04:** the shared skill has judge records and post-round fixes, but the prior judge check reports its digest stale. Reconcile current applicability and no-regression evidence.

## Candidate `0cc1716` follow-up

Commit `2437c26` makes the area selector fall back to the full suite on uncertain dependencies and runs required concurrency templates through the checker and integration gate. `tmp/suc55/docfix58.log` records 23 selector tests and six concurrency tests passing, including concurrent SQLite updates and a deliberately broken operation. These synthetic-project results do not establish integration with a real application's runner, hooks or CI, or the adequacy of its shared-state test. Phase 45.1 and the other outstanding checks remain open.

The current Makefile checker findings were corrected in `9091b7d`; `tmp/suc55/makefind.log` records 74 passing tests. Judge loop 54.6 reviewed and corrected `ai-kit-project-rules` alongside three other existing skills; their post-fix digests are stale by design, not fresh rejudgments. The strict gate remains open, with no waiver.

## `d2d65ec` follow-up evidence

The quick summaries for `261213-u61`, `u62` and `u63` record project-local test inventory, safe managed-asset refresh and GitHub/GitLab CI proposals. The tested worktree was `b652ab4`, subsequently committed as `d2d65ec`. `tmp/suc55/focused64.log` records 83 passing tests across five area modules, including local generated `make test-ci` runs with synthetic providers; the refresh rehearsal preserved an edited concurrency starter. These are not hosted-pipeline or real-application integration evidence.

`tmp/suc55/test63.log` records 300 passing modules and 57 installer checks; `tmp/suc55/smoke63.log` records passing lint checks and an initial dogfood failure on an older worktree with W027. After a migration rehearsal, `tmp/suc55/dog63.log` records dogfood passing with advisories, including stale judge digests. The summaries record a passing dist check, and `tmp/suc55/install63.log` records successful scratch installer dry run, install and repeat. These are recorded results, not checks rerun for this update.

## Outstanding checks

Close the Phase 45.1 prerequisite; establish smart selection and the appropriate concurrency test in a real application's runner, hooks and CI, and verify all area criteria and actual container capabilities. Resolve the existing project validation and architecture limitations, judge evidence and host-pipeline uncertainties before closing; synthetic provider runs do not prove a live pipeline. Run the remaining project gates against the closing target. In the earlier report, no suite, installation or live container operation was run; direct source reads replaced the unavailable graph service.
