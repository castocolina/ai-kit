# Phase 51: Trustworthy notices and macOS - Context

**Gathered:** 2026-12-13
**Status:** Ready for planning; decisions delegated by the offline owner

<domain>
## Phase Boundary

Deliver WAKE-04 and WAKE-05 for generic session wakes. Phase 50 owns quota policy, capture, reconnect recovery and the shared session-wake core; this phase provides a disjoint notice/platform adapter for parent integration.
</domain>

<decisions>
## Implementation Decisions

- **D-01: Honest notices.** Before composing a notice, check the relevant session-store path and the availability of the notifier using injected local seams. Distinguish store absent, session absent, check unavailable and session found; report only what was actually checked. Missing store text contains `session store not found at <redacted path>`, without leaking the real path. Include host, shortened session id, reason and a safely rendered, platform-appropriate log command; never put raw payloads, secrets or untrusted strings into a command. A journal command is shown only for systemd; other platforms get the correct supported equivalent or an explicit unavailable label.
- **D-02: Readability and failure.** Request a long readable timeout from the notifier where supported; a desktop's override is outside our control and must not be claimed. The journal/log remains the fallback. Missing notifier, invalid path, nonzero exit or timeout never fails the wake, blocks cleanup, or falsely claims delivery. Tests use fake notifier and stores, never the desktop session.
- **D-03: macOS.** Choose the WAKE-05 permitted explicit unsupported refusal for this phase: before any scheduler write or subprocess, generic or quota arm on Darwin returns a clear `unsupported` message; it must not fall through to a fake systemd success. Existing wake work on Linux remains unchanged. The macOS notice/wake behavior is unverified on a real Mac; a future launchd implementation may replace the refusal. A deterministic platform adapter and synthetic Darwin tests prove the refusal, not live macOS behavior.
- **D-04: Cross-phase contract.** The adapter accepts typed, sanitized check results and a platform identifier, not raw quota events; it computes no subscription caps or timed quota resumes. It remains usable for non-quota and opt-in network recovery notices. Phase 50 enforces positive personal subscription and window evidence at arm, refresh and fire, including stale jobs; this adapter never weakens that rule. Parent connects the adapters to `fire.py`, `arm.py`, tests, README and `SKILL.md` after both plans complete, and owns JDG-04 judging and integration.
- **D-05: Parallel ownership.** Phase 51 writes only its new isolated adapter and dedicated tests; Phase 50 owns existing wake package files, documentation and existing tests. Neither plan edits the other's files. The parent performs shared-file changes and integration after both work streams finish.
</decisions>

<canonical_refs>
## Canonical References

- `.planning/PROJECT.md` — honest confidence and configuration safety.
- `.planning/REQUIREMENTS.md` — WAKE-01 through WAKE-06.
- `.planning/ROADMAP.md` — Phases 50 and 51.
- `.planning/milestones/v1.3-phases/26-session-self-resume-and-opengsd-quota-rules/26-RESEARCH.md` — historical, not current, platform evidence.
- `skills/ai-kit-session-wake/SKILL.md` — current host-specific limitations.
- `.planning/phases/50-the-5-hour-wake-grid-and-limit-capture/50-CONTEXT.md` — quota and recovery safety contract.
</canonical_refs>

<code_context>
## Existing Code Insights

`skills/ai-kit-session-wake/ai_kit_session_wake/fire.py` has a best-effort `notify` and `give_up`; `hosts.py` locates session stores; `units.py` is systemd-specific; `arm.py` tests systemd availability. Phase 51 adds a separate adapter without changing these files until parent integration.
</code_context>

<deferred>
## Deferred Ideas

Actual launchd support and owner-attended Mac checks are not claimed by this plan. Owner controls subsequent integration, judging, live verification and deployment.
</deferred>
