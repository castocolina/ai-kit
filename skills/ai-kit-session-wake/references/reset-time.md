# Quota evidence and reset times

Load this when asked about reset timing, quota eligibility or the StopFailure hook.

Quota-derived calculation, timing, companion creation and capture require positive, current
personal-subscription evidence and an explicit matching personal usage window. Evidence must bind
the source, account and window and be fresh; revalidate at arm, refresh and fire. A reset line,
429, model, event type or timestamp does not establish eligibility. Enterprise, API, mixed,
contradictory, stale and unknown evidence permit no quota calculations or timed quota resumes.
The default evidence seam returns unknown: no real-host personal-plus-matching-window adapter has
been verified. Synthetic evidence exercises policy; it is not live proof.

The CLI accepts `--reset-text` and `--reset-at`. Passing either proves nothing: the same approved
personal window must still be confirmed by the evidence adapter at arm, refresh and fire. Do not
pass raw limit text as a workaround. There is no native guarded companion.

An eligible synthetic reset uses a 60-second margin; the resulting time is inferred, not
host-stated. With a synthetic trusted adapter only, five-hour grid slots are stored from an
immutable first-window anchor through seven days, and a session deadline can add one pre-expiry
wake 60 seconds before that deadline. The default adapter returns unknown, so production quota
scheduling is unavailable. Never extrapolate a deadline from a percentage.

The older optional Claude `session-wake` StopFailure hook fails closed. It does not read or
process an unverified event and cannot refresh a wake. It is not account or window evidence and
not capture consent. The payload shape remains unverified.

Legacy reset-derived or indistinguishable quota-capable jobs must be neutralized without deleting
unrelated artifacts; preserve an independent generic wake where safely possible. The current
refresh and fire paths attempt to disable an unverified quota timer; a fire can require refresh to
restore the generic timer. If cleanup fails or its result is uncertain, report that the old timer
may still fire, not that suppression succeeded. Do not hand-edit state or units. External
companions need separate owner-controlled cleanup; see `companion.md`.
