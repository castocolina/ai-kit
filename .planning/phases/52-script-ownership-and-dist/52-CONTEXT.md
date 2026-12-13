# Phase 52: Script ownership and a committed dist — Context

**Gathered:** 2026-12-13
**Status:** Planning against an upcoming integrated tree; assumptions require revalidation at execution.

<domain>
## Phase Boundary

Deliver DIST-01, DIST-03, DIST-05, DIST-09, ARCH-01 and ARCH-02: establish script ownership, a reproducible committed distribution, copy-safe shared dependencies, and nonvacuous architecture checks. Phase 53 owns host sync, installer migration and the full installation documentation.
</domain>

<decisions>
## Decisions and Constraints

### Owner direction for this planning run

- **D-01:** The parent integrates prior work in order. Plan for `skills/ai-kit-project-rules/` containing the former seven rules skills, commit-fold and `ai_kit_rules_common`; `decisions-advisor` and `decisions-classifier` replace `jev-fast-decision`, whose six legacy scripts remain as symlinks only. These are upcoming-tree assumptions, not claims about this checkout.
- **D-02:** Use a minimal deterministic stdlib generator, an explicitly bounded safe distribution manifest, full vendor/resource closure and tests with zero installation side effects. Tests must not read real global configuration or invoke real host CLIs.
- **D-03:** Preserve previous owner material. The older DIST-05 instruction to delete the tracked jev scratchpad conflicts with this run's explicit no-deletion direction: retain it and its history, inventory it as historical research, and report that literal acceptance criterion unresolved until the owner authorizes a safe resolution. Never silently declare it satisfied.
- **D-04:** No implementation, deployment, staging, commits, delegation, model use, indexing, network, or host invocations in this planning run. Only these two phase documents may be written. Normal GSD hooks, discussion logs, independent planner/checker and state updates are therefore not run.

### Distribution design (planner proposal)

- **D-05:** Inventory actual integrated-tree skills, executable entries, static and dynamic imports, relative resources and declared skill-to-skill calls. For `ai_kit_spec`, compare scratch-directory copy simulations for vendor-per-consumer and group closure, then choose per-consumer real-file vendoring where it satisfies standalone code imports. Explicit user-invoked skill chaining remains an optional named skill dependency, not a Python import. Record observed results; do not claim the real `npx` behavior was verified.
- **D-06:** The generator consumes an explicit repository-owned source-to-destination manifest with safe relative paths and exclusions. Generate under a caller-specified output root; the default build updates only manifest-owned generated paths and refuses unknown, modified, colliding or unsafe existing material rather than deleting it. `--check` is read-only and compares bytes, file types, executable modes and the complete managed path set. Disallow escaping links, cycles, path traversal, special files and destination collisions. Legacy compatibility symlinks are excluded as skills; permitted in-skill links are copied as real bytes only when their resolved targets remain inside an explicitly allowed source root.
- **D-07:** Shared JSONC scanning and atomic JSON writing have one canonical stdlib implementation; build-generated copies may exist only as manifest-declared, byte-identical vendors. Preserve existing parse failure, formatting, mode, backup and atomic-replace behavior at all callers. Enforce no new handwritten copies with a nonvacuous structural rule.
- **D-08:** Hooks own their execution dependencies without importing or invoking paths inside another skill folder. Preserve existing fail-open, deadline and `--only-if-armed` semantics. Tests exercise linked-hook layouts in isolated fixtures, with fake subprocesses and no actual scheduling.
- **D-09:** Whole-tree layering rules must specify permitted directions, dynamic path loading and narrowly justified exceptions, and test a passing control plus an injected forbidden example for every rule. Keep the existing AST-only architecture-test convention; do not claim static checks prove all dynamic behavior.

### Public distribution caveat

The research records a local directory copy as verified in 2026, but a GitHub tree-URL container route is unverified and the repository shorthand was observed to select source first. Do not promise that either route installs trimmed output until verified with a hermetic fixture or separately authorized evidence. The execution plan must report this acceptance gap if proof is unavailable; it must not install packages or use the network in tests.
</decisions>

<canonical_refs>
## Canonical References

- `.planning/ROADMAP.md` — Phase 52 boundaries, dependencies and acceptance criteria; Phase 53 boundary.
- `.planning/REQUIREMENTS.md` — DIST-01/03/05/09 and ARCH-01/02, including required vendor-versus-group spike.
- `.planning/PROJECT.md` and `.planning/STATE.md` — project constraints and current state; state is not proof of upcoming integration.
- `.planning/research/2026-11-02-next-milestone/13-orphaned-scripts.md` — historical ownership inventory; revalidate dynamic callers and do not delete research.
- `.planning/research/2026-11-02-next-milestone/14-dist-layout-and-install.md` — distribution and vendoring proposal, including resource-lookup risks and unverified public route.
- `.planning/research/2026-11-07-skill-distribution-today.md` — historical source/distribution and copy-install findings.
- `.planning/phases/32.3-batch-3-execution-and-session-skills/32.3-CONTEXT.md` — canonical secret scanner and copy-parity decisions.
</canonical_refs>

<code_context>
## Existing Code Insights

- `tests/test_arch.py` parses Python without importing source and already has cross-skill checks and `TestArchNonVacuity`; its literal-path rule is not proof of dynamic closure.
- `tools/config_doctor_readers.py`, `tools/config_doctor_appliers.py` and `tools/setup.py` are current scanner/writer starting points; find other live callers in the integrated tree.
- `tools/hooks/claude_session_wake.py` currently resolves a skill-tree shim; the integrated hook tree must be rechecked after Phase 51.
- `skills/ai-kit-spec-review/ai_kit_spec/` owns shared code and resources. The pre-integration layout is not the future inventory.
- A read of sibling `../rules` showed the combined skill and its common package; `../decisions` showed the two new decision skills and a legacy scripts-only directory. This is partial evidence, not proof of the final merged tree or its six links.
</code_context>

<deferred>
## Deferred and Unresolved

- Phase 53: real host synchronization, copy updates, host-specific deduplication and installer migration.
- The owner-material preservation conflict and public-route proof above remain open; they block claiming all literal phase criteria passed, not writing a plan.
- No independent GSD checker or cross-AI review was run under the user's restrictions.
</deferred>
