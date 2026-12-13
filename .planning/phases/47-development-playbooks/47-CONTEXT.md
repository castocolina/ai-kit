# Phase 47: Development-loop playbooks — Context

**Gathered:** 2026-12-13
**Status:** Decisions captured; independent planning gates deferred

<domain>
Deliver standalone procedures for session start, worktree creation, task/plan/phase close, CI wait, PR review, delegation and quota. Phase 46 supplies runbooks; Phase 44.3 owns one-time worktree initialization. Do not repeat close tests at startup.
</domain>

<decisions>
- **D-01:** [auto] Ship complete, step-by-step event playbooks, not pointers or summaries. Helpers propose and inspect only; side effects require the existing workflow and its consent gates.
- **D-02:** [owner] Use `propose(root: Path, *, kind: str = 'cli') -> dict` with `proposals`, `checks`, `unresolved`; each proposal has relative `path`, `original_sha256` (hex or null if absent), `content`, and `owned` (unmodified managed or absent). Modified, foreign, unsafe and symlinked destinations are not owned. Never overwrite them.
- **D-03:** [auto] Preserve existing user hooks when proposing worktree bootstrap; use the existing one-time initialization rather than creating a competing initializer. Missing project-local GSD is reported, not installed silently.
- **D-04:** [owner] WAKE-03 decision: retain quota/reset and wake logic in the existing session-wake library/CLI; playbooks and runner use that boundary, not a second implementation. Only personal verified caps count; unknown stays unknown, enterprise/API caps are not inferred, and network/VPN recovery requires opt-in. The playbook instructs arm before stopping, disarm at end, and a local-time/current-step/start-time ping. Do not automate live host or network calls in helpers.
- **D-05:** [auto] Re-read verdicts and summaries immediately before close text; compare fresh counts, report unknown rather than inventing results. Capture ownership at unit start; cleanup only resources provably created by that run, report the rest, and respect host deletion restrictions.
- **D-06:** [owner] Independent workers own central CLI, generated rules/docs, brief builders and superpowers adapters. This plan's implementation owns only new `scripts/playbooks*.py`, `assets/playbooks/`, and `tests/test_project_rules_playbooks*.py`. Provide explicit contracts for parent integration.
</decisions>

<canonical_refs>
- `.planning/PROJECT.md`, `.planning/REQUIREMENTS.md` (RULE-06, 17–19, 28–31, WAKE-03), `.planning/ROADMAP.md` §Phase 47.
- `skills/ai-kit-project-rules/scripts/area_container.py` — existing proposal and ownership pattern.
- `skills/ai-kit-project-rules/scripts/flow_git.py`, `skills/ai-kit-project-rules/scripts/fold.py` — existing Git and folding seams.
- `skills/ai-kit-session-wake/ai_kit_session_wake/cli.py`, `skills/ai-kit-session-wake/ai_kit_session_wake/reset_parse.py` — wake and reset boundary.
</canonical_refs>

<code_context>
The existing container proposal returns the requested shape and computes managed-content digests; reuse its conventions without assuming its probes are safe for this task. The session-wake CLI exposes arm/disarm/done; its existing reset parser is the source of reset parsing. Parent integration must connect the proposed playbooks, hooks, delegation header and end-of-unit call without overwriting sibling work.
</code_context>

<deferred>
The five-hour grid and live limit capture belong to Phase 50; host-hook dispatch belongs to Phases 48–49. Independent GSD researcher/planner/checker, workflow hooks, index refresh, cross-AI review, judge, owner confirmations and live checks are deferred by this run's explicit restrictions. These decisions are autonomous selections, not claims of fresh owner interaction or completed verification.
</deferred>
