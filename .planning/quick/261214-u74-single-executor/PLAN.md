# Single Executor Quick Plan

**Goal:** Implement the FINAL OBJECTIVE in `.planning/goals/2026-12-13-v2-recovery.md`: one discoverable `ai-kit-spec-execute`, with native GSD handoff and Superpowers as the only in-kit executor.

**Constraints:** Keep `ai-kit-spec-superpowers.py` and existing plan/scalar/state formats compatible; preserve already-armed wake and resumed runs. Never maintain a second discoverable skill or duplicate prompt. Preserve historical plans, audits, judge records and other historical evidence. Include explicit Ponytail guidance in the skill and native/external implementation and fix instructions; do not assume Ponytail is installed. Respect existing consent, trust, validation, resource and scratch-cleanup rules.

## Tasks

### 1. Combine routing and execution

**Files:** `skills/ai-kit-spec-execute/SKILL.md`, `detect_framework.py`, `skills/ai-kit-spec-execute-superpowers/` (shim, package, references and evals); `tests/test_ai_kit_spec_execute_router.py`, `tests/test_ai_kit_spec_superpowers.py`, `tests/test_superpowers_reentry.py`, `tests/test_superpowers_review_reentry.py`.

- [ ] First add focused regressions: conversation signal outranks document and repository markers; GSD invokes only `/gsd-execute-phase`; Superpowers enters the existing executor; unknown asks instead of guessing; detection errors do not silently route. Cover direct execute/resume and quota-wake triggers, plus writing/reviewing and inline-executor near misses. Run the affected tests and confirm the new cases fail for the intended reason.
- [ ] Put framework detection and its error handling before the existing Superpowers steps in the single `skills/ai-kit-spec-execute/SKILL.md`. Merge both descriptions, eval cases and trigger queries, retaining the existing Superpowers workflow, safety checks, review, folding, consent and wake lifecycle. Move the shim, package and references alongside the combined skill without renaming the shim or changing persisted state formats; remove the old discoverable `SKILL.md` and duplicate prompt.
- [ ] Add the explicit smallest-complete-change, caller/test verification, reuse, no speculative abstraction, safety/full-scope and unverified-risk guidance to the skill and all native and external implementation/fix dispatch instructions. Update live relative paths. Rerun the focused cases; all pass.

### 2. Migrate installs, selections and live callers

**Files:** `tools/dist_manifest.json`, `tools/build_dist.py` and installer/setup code as applicable, `pyproject.toml`, `skills/ai-kit-spec-goal-prompt/`, live skill references, `README.md`, `AGENTS.md`, relevant `tests/test_dist*.py`, `tests/test_install.sh` and caller/config/wake tests.

- [ ] Trace existing ownership metadata, selection persistence and wake payloads before changing migration. Add tests for fresh installs and upgrades from router-only, adapter-only and both selected: the new selection is present once, dependencies are retained, and repeating the upgrade is idempotent. Test owned copy and symlink installs separately; unowned or modified legacy content and unrelated config survive unchanged, with a clear conflict/refusal instead of destructive replacement.
- [ ] Preserve actual old shim paths referenced by persisted scalars or already-armed wake payloads using an ownership-checked compatibility path or safe re-resolution; do not leave an old discoverable skill. Test a pre-upgrade armed wake and an in-progress plan through resume, dispatch and owned wake close, including a missing or user-owned legacy path that must fail safely. Do not rewrite user-owned state or run config text as commands.
- [ ] Implement the smallest migration using existing ownership and atomic-write patterns. Update the distribution closure, packaging and recorded adapter-only selections; replace live callers and documentation with the combined skill and new shim location, including goal-prompt and project-rules references. Keep historical records unchanged. Regenerate `dist/skills` with `python3 tools/build_dist.py`; `python3 tools/build_dist.py --check` must pass. Rerun the focused install, selection, wake and caller tests.

### 3. Verify the final candidate

- [ ] Run the focused router, executor, re-entry, dispatch-guidance, wake, install, distribution and live-reference tests using the repository's test conventions; confirm failures are fixed, not waived. Run isolated scratch-HOME **and isolated working-directory** install/upgrade/repeat scenarios and compare project-config checksums before and after. Confirm supported available hosts list exactly one `ai-kit-spec-execute` and no legacy skill; record unavailable hosts as unverified.
- [ ] Run the repository's `skill-judge` loop on the combined skill, with independent judges and lane pings per `AGENTS.md`; record verdicts, findings, fixes and digest status, and escalate an unmet bar or unavailable reviewer rather than claim a pass.
- [ ] On the final tree run `make dist-check`, `make test`, `make lint`, `make check-dogfood`, `make e2e-docker` where a container engine is available, and applicable pre-push hooks with their real hook context. Run `make test-env-matrix` if test infrastructure changed. Record commands, candidate, counts and limitations; do not claim unavailable container, host or hook checks passed. Respect push consent and do not push if required gates fail.
- [ ] Use a unique owned scratch directory with inherited `TMPDIR`, cleanup traps and resource checks; verify it is gone. Check the final diff for accidental historical edits, stale live references, generated-dist drift and unrelated changes.

### Review follow-up

- [ ] Make the migration wizard preselect the combined executor independently for each selected host whose prior selection included either legacy skill; retain the user's other selections. Add behavioral upgrade regressions for mixed host selections.
- [ ] Preserve foreign copies during uninstall without blocking removal of unrelated owned skills. Add a behavioral regression covering both in one uninstall.
- [ ] At Restore, require a unique bare filename and valid pins; reject ambiguous filenames and invalid pins safely. Add behavioral regressions for valid and rejected restores.
- [ ] Align Superpowers `references/fold-step.md` checkpoint/ready transition with project-rules `references/adapter-guide.md` and `references/fold.md`: check the recorded PR after checkpoint; stop for an expected GitHub draft with `pr: none`, and verify the remote target and skip `ready` after a successful MVP target push. Add behavioral regressions for failed PR creation, successful MVP target push, and the normal draft-to-ready path.
