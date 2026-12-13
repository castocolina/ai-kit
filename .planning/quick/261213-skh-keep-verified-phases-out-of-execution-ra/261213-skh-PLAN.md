---
status: complete
---

# Keep completed and verification-review phases out of execution rails

**Goal:** Preserve numeric phase order while routing completed phases to verification only and checking existing verification reports before any further work.

**Evidence:** The installed `.codex/gsd-core/bin/lib/phase-status.cjs` maps the completion predicate to `disk_status: complete` via `toDiskStatus`. `has_verification` only means a verification file exists; it does not establish its verdict or completion.

## Task

**Files:** `skills/ai-kit-spec-goal-prompt/scripts/gp_sections.py` and narrowly related goal-prompt tests.

1. Partition phases once: `disk_status: complete` means verify only; an existing report without complete status requires checking its verdict first; all others retain their existing gap and execution rails. Only unresolved work within the requested scope may proceed after review; report an unknown or unreadable verdict rather than assuming success or executing.
2. Exclude both groups from unconditional planning, execution and cross-AI metadata retrofit lists. Scope the blanket cross-AI frontmatter rule to plans being executed, and ensure per-phase instructions do not override these conditions. Preserve native mode and numeric order.
3. Cover mixed phases, decimal numbers, both execution modes, plans and missing metadata, gaps and completed phases. Adjust the 120-row wrapping fixture to use genuinely unverified phases; update the golden input for phase 16 to complete if needed. Check pinned phrases.
4. Orchestrator regenerates both goldens with `UPDATE_GOLDEN` using the parallel test runner, syncs dist, runs all goal modules, performs a real isolated render of phases 16–17, and runs full local and clean-room checks.

**Acceptance:** Completed phases are verify-only; a report alone triggers verdict review, not unconditional execution or a success assumption. Other unfinished phases retain their existing rails and requested scope.
