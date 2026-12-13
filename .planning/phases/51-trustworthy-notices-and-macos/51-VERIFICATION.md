---
phase: 51-trustworthy-notices-and-macos
verified: 2026-12-13
status: human_needed
---

# Phase 51: Goal-backward verification

**Scope:** WAKE-04 and WAKE-05. Requested candidate `4e5ff04` is the parent of checkout HEAD `00434c3`; the intervening commit changes only Phase 53 and 54 planning evidence. No suites were run for this verification.

## Criteria and evidence

1. **Checked, readable notices — synthetic evidence.** `skills/ai-kit-session-wake/ai_kit_session_wake/platform_notice.py` distinguishes found, missing session, missing store with redacted path, and unavailable checks; it constructs a validated systemd journal hint, requests 30-second expiration and reports that display is unconfirmed. It catches notifier errors and timeouts. `fire.py` integrates the adapter; `tests/test_wake_platform_notice.py` exercises synthetic cases. The staged check at `bbcdff2` reports 10 notice tests and 60 wake-fire tests passed. This does not prove a real desktop displayed or retained a notice.
2. **macOS — explicit refusal, not launchd.** `platform_refusal` reports unsupported and unverified on Darwin; `arm.py` calls it before arm resolution. Synthetic platform tests are not a Mac observation. Owner-attended Mac confirmation remains required before dropping the unverified label.
3. **Skill judge — qualified evidence.** `.planning/judge/REJUDGE.md` records the 54.1 session-wake result as A, 94.4%, above the 51 baseline of 92%, from one available judge. The verdict contains two highs; `.planning/judge/verdicts/54.1/ai-kit-session-wake/r1/fixes.md` records fixes and says the digest is stale by design. The recorded strict check flags that staleness; it is not a fresh post-fix verdict.

## Outstanding

Observe the notice and fallback on an actual supported desktop and the refusal on a Mac, with owner participation as appropriate; retain the unverified label until then. Recheck final integrated gates and judge records: the phase summary remains pending, and the staged-check log is not a complete `make test` result for the candidate.
