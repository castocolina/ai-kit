# 54.9 round 1 fixes

The fix commit subject is `Route fold instructions through project rules and preserve executor progress`. The judged digest is stale by design until the next judge loop.

- `D7-1` — Added an eval covering a real legacy fold checkbox and a near miss containing prose, a fenced marker, and an unrelated project-rules mention. Only the near miss gets the canonical in-memory todo; both plans remain unchanged and execution stops before dispatch.
- `D8-1` — Code review publishes the answered fix prompt atomically and claims each dispatch exclusively. Re-entry inspects the saved native status or subprocess outcome before advancing. Missing, failed, or ambiguous results stop for the owner. An authorized retry preserves the earlier result and appends to the report. Attempt artifacts stay flat for existing cleanup.
- `D8-2` — Same-task fix rounds 1–3 without a resume record verify the saved injection against the last dispatched key and reuse it. The stdlib validator rejects malformed or split-line identity fields before writing scalars. Fresh, pinned, unpinned quota, and escalation routes retain their existing selection rules.

The focused restart tests run the documented shell blocks with synthetic state and no real host calls.
