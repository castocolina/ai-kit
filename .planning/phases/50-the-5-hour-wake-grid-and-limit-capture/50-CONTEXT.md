# Phase 50: The 5-hour wake grid and limit capture - Context

**Gathered:** 2026-12-13
**Status:** Ready for planning; decisions delegated by the offline owner

<domain>
## Phase Boundary

Deliver WAKE-01, WAKE-02 and WAKE-06, with WAKE-03's shared-logic decision honored across wake, rules and runner. Add the owner's opt-in local network/VPN disconnect recovery. Session wake remains generic, not Claude-only. This phase does not perform a live capture or claim that an unobserved host payload supports the feature.
</domain>

<decisions>
## Implementation Decisions

- **D-01: Evidence before quota behavior.** Every quota grid, near-exhaustion wake, reset-derived timer, companion and quota capture requires positive, current evidence of both a personal subscription and the particular personal usage window. A rate-limit event, 429, reset text, model, host name or missing account field alone proves neither. Enterprise, API, mixed, stale, ambiguous and unknown evidence bypasses all quota-cap calculations and timed quota resumes, even when an event supplies a reset. Record provenance and uncertainty, not raw evidence. A synthetic adapter may show the complete path; where the real host has no verified source, report unavailable rather than assume.
- **D-02: Protect existing wakes.** Generic non-quota death recovery remains available where the host primitive supports it. At arm, refresh and fire, including after restart and account/evidence changes, classify each scheduled cause. Remove or neutralize only ai-kit-owned quota-derived deadlines and companions that cannot pass D-01; do not cancel an independent non-quota wake. Legacy reset-derived or indistinguishable timed jobs are unsafe quota jobs until proven otherwise; neutralize them without deleting unrelated artifacts. Recheck at fire to close stale timer and race paths. Report when cleanup cannot be confirmed; never claim suppression while an old job can still resume.
- **D-03: Grid and exhaustion.** For an evidenced personal five-hour window, anchor the grid to the first observed window timestamp, persist it and calculate later slots deterministically with an inclusive seven-day horizon. Near-exhaustion uses only a verified, timestamped session-specific exhaustion deadline; schedule just before it with an explicit bounded safety margin, never extrapolate a deadline from a usage percentage. Unknown/stale/past deadlines produce no near-exhaustion job. Use one lock-protected quota slot coordinator: two sessions racing for the same account/window/slot create exactly one slot job, with a durable set of exact session IDs so neither session is lost; at fire each session is checked and resumed independently under its own lock. No most-recent session.
- **D-04: Shared policy.** Phase 47 owns WAKE-03's choice; reuse its actual shared interface if present at implementation, without a dependency preflight now. If absent, the parent integration owner decides placement before merging; do not invent parallel policy implementations. The wake package consumes a small host-neutral evidence/decision contract; provider-specific readers are adapters.
- **D-05: Network recovery.** Off by default, explicitly enabled by the owner per local session. Detect a transition from locally observed disconnected to connected using a supported local OS state signal, including an explicitly identified local VPN connection if available. No remote probes, endpoint monitoring, traffic inspection, inference that a VPN is down from general connectivity, privileged operations, VPN control or arbitrary commands. With no trustworthy local signal, say unsupported and leave the ordinary wake unchanged. Recovery requests the existing exact-session, liveness and lock-guarded resume path, at most once per disconnect/reconnect transition; revocation, dead watchers, duplicate events and restart are handled safely. No new always-on daemon is assumed; an actual supported local event source must be identified during implementation and otherwise refuse the feature. Synthetic event sources drive tests.
- **D-06: Capture privacy.** Opt-in, one eligible event only, separately revocable. Capture only explicitly allowlisted structural field names and typed, non-sensitive normalized values; unknown keys and arbitrary strings are discarded rather than redacted heuristically. Never persist or print raw payloads, tokens, paths, identifiers, transcript text or exception bodies, including on parse failures. Store locally with private permissions and atomic creation; explain its location and deletion. A synthetic event proves behavior; real capture is an owner-controlled future action, not this planning run.
- **D-07: Safety and compatibility.** Preserve exact session identity, host/process liveness checks, existing ownership and cleanup protections, locking, bounded attempts and fail-open reporting. The existing 24-fire safety ceiling is a wake-attempt ceiling, not a subscription quota cap; keep it for generic wakes. No unverified host format is promoted to verified. Scope artifacts and fixtures to scratch homes.

### Agent discretion

Choose the smallest implementation consistent with these contracts. The bounded pre-exhaustion margin must be named, tested and documented; do not make unsupported host promises. Parent controls cross-phase integration and judging.
</decisions>

<canonical_refs>
## Canonical References

- `.planning/PROJECT.md` — privacy, confidence and portability.
- `.planning/REQUIREMENTS.md` — WAKE-01 through WAKE-06.
- `.planning/ROADMAP.md` — Phases 47, 50 and 51; Phase 47 owns WAKE-03.
- `.planning/milestones/v1.3-phases/26-session-self-resume-and-opengsd-quota-rules/26-RESEARCH.md` — historical evidence, limitations and safe resume invariants; not current proof.
- `.planning/milestones/v1.3-phases/26-session-self-resume-and-opengsd-quota-rules/26-CONTEXT.md` — original wake lifecycle.
- `skills/ai-kit-session-wake/SKILL.md` and `skills/ai-kit-session-wake/references/reset-time.md` — current documented behavior, parts superseded by D-01 and D-02.
</canonical_refs>

<code_context>
## Existing Code Insights

`ai_kit_session_wake/arm.py`, `state.py`, `units.py`, `fire.py` and `hosts.py` implement per-session systemd scheduling and guarded resume; `tools/hooks/claude_session_wake.py` currently passes inferred reset text without subscription verification. `tools/claude_payload.py` is a possible status-line input, not evidence that account or exhaustion fields exist. Existing `tests/session_wake_fakes.py` and wake tests provide seams and synthetic homes. The historical phase-26 research records macOS and hook-payload gaps.
</code_context>

<deferred>
## Deferred Ideas

Owner-attended real event capture and real host/OS validation remain unverified future checks. Phase 51 owns notice and macOS deliverables; parent integrates both independent plans.
</deferred>
