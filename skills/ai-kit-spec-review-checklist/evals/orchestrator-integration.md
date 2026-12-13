# /ai-kit-spec-review Orchestrator — Test Scenarios

TDD record for the `/ai-kit-spec-review` slash command. The component subagents it dispatches (`ai-kit-spec-review-checklist` reviewer and `ai-kit-spec-review-fixer` fixer) are tested independently in their own evals folders. This record stays in the checklist's evals, where it was first written, so that the orchestrator's judged eval set (`skills/ai-kit-spec-review/evals/`) is unchanged; no eval or test reads it.

## Component evidence (already verified)

- **Reviewer** — `skills/ai-kit-spec-review-checklist/evals/test-scenarios.md` records 1 baseline RED run without the skill and 4 runs with it; one of those (Scenario 3) exposed a grounding loophole, closed by 2 REFACTOR re-runs (grounding rule + no-downgrade clause).
- **Fixer** — `skills/ai-kit-spec-review-fixer/evals/test-scenarios.md` records 1 baseline RED run without the skill and 2 runs with it; one of those (the scope-creep pressure run) exposed a loophole, closed by 1 REFACTOR re-run (all-or-nothing-per-finding).

## End-to-end attempt

A general-purpose subagent was given the `/ai-kit-spec-review` body verbatim and asked to orchestrate the loop on a synthetic design fixture (`design-integration.md`).

**Result:** the subagent did NOT dispatch a sub-subagent reviewer. Instead it role-played the reviewer in its own context, produced a Variant B review report, and stopped — no fixer dispatch, no second iteration, no orchestrator self-report.

**Diagnosis:** the orchestrator's job (dispatching fresh subagents per iteration) requires the executor to actually invoke the `Agent` tool. When the executor is itself a subagent dispatched via `Agent`, two things may interfere:
1. The Sonnet subagent may rationalize that "I already have the context, I'll just review directly" — defeating the orchestrator role.
2. Subagent-from-subagent dispatching may not be reliably available or recognized inside the inner subagent's tool set.

This means the slash command cannot be TDD-verified end-to-end via a subagent simulation. It must be invoked from the main session by the user (the harness's intended path: user types `/ai-kit-spec-review <doc-path>`, the main assistant — which has the `Agent` tool natively — executes the orchestrator body).

## Status

- Component skills: ✅ TDD-verified.
- Slash command body: ✅ written per command-creator conventions; verified to load and to surface in the available-skills list with the correct description.
- End-to-end loop: ⚠️ **must be validated manually by the user** by invoking `/ai-kit-spec-review <path>` against a real design or plan document. The first real run is the integration test.

## What the user should look for on first real run

| Check | Expected |
|---|---|
| Step 0.7 resolves REVIEWER_LIST before the first dispatch (1 entry unless ai-kit's config.toml [lanes] configures cross-AI double mode) | Yes — visible as the Bash calls to ai-kit-spec.py detect-runtimes/probe-quota/resolve-reviewers, before the first reviewer Agent/Bash dispatch |
| Reviewer subagent dispatched (visible as `Agent` tool call) | Yes — native reviewers use the model `REVIEWER_LIST` resolved (omitted/session-default unless a `config.toml` lane pins one); external reviewers (if configured) run via `Bash`, not the `Agent` tool; paths only in prompt |
| Step 1.5 binds EFFECTIVE_REPORT_PATH every iteration (running the merge when REVIEWER_LIST has 2 entries, a round log `lanes.jsonl` exists or the fold-check file is non-empty) | Yes — Step 2 reads EFFECTIVE_REPORT_PATH from disk, never text still in a subagent's context |
| Each iteration is a NEW reviewer subagent | Yes, separate dispatches |
| If Issues Found and iter < cap, fixer subagent dispatched | Yes, separate dispatch |
| Reviewer and fixer never the same subagent | Yes |
| Final user-facing message follows one of the Step 5 Surface rows (for example Approved, Approved (partial), Issues found with revisions not authorized, Cap reached, Escalation Required, Insufficient info, Failure) | Yes |
| Document on disk modified only by the fixer subagent, never by the orchestrator (main assistant) | Yes |

If any of those fail on the first real run, the slash command body needs a patch, and a new entry should be added below.

## Known patch candidates (pre-emptive)

These were not observed because the end-to-end couldn't be simulated, but are worth watching for in real use:

- The orchestrator main-assistant may try to summarize the reviewer's report instead of parsing only the `Status:` line. If it does, tighten Step 2 with an example of the parse.
- Cleanup removes the whole `$RUN_TMP_DIR` at once, and only on a plain `Approved` (or a stop before the first dispatch) with no pending lane and a passing ownership check; every other outcome keeps it. Verify no per-run artifact survives outside that directory.

Rows above were brought in line with the orchestrator's SKILL.md (Steps 1.5 and 5, Cleanup) on 2026-12-01; that file stays the source of truth.
