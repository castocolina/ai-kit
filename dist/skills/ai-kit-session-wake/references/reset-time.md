# Quota evidence and reset times

Load this when asked about reset timing, quota eligibility or the StopFailure hook.

Quota-derived calculation, timing, companion creation and capture require positive, current
personal-subscription evidence and an explicit matching personal usage window. Evidence must bind
the source, account and window and be fresh; revalidate at arm, refresh and fire. A reset line,
429, model, event type or timestamp does not establish eligibility. Enterprise, API, mixed,
contradictory, stale and unknown evidence permit no quota calculations or timed quota resumes.
The production adapter accepts only an explicit owner attestation for one exact Claude session;
it cannot independently verify billing or establish the window from authentication. Claude's
read-only auth status must corroborate the organization and first-party claude.ai authentication.
Missing corroboration and credential, gateway or proxy overrides fail closed.

The CLI accepts the legacy `--reset-text` and `--reset-at` flags. Passing either proves nothing:
the same approved personal window must still be confirmed by the evidence adapter at arm, refresh
and fire. When accepted and matched to that window, either flag retimes the session timer itself to
the inferred reset wake; it does not preserve an independent hourly wake. After evidence expires,
an ordinary refresh may be needed to restore hourly recovery. This legacy timer is distinct from
the separately scheduled quota grid, which is scheduled alongside an hourly arm. Do not pass raw
limit text as a workaround. There is no native guarded companion.

A reset-derived wake uses a 60-second margin; that time is inferred, not host-stated. Grid
slots use an immutable anchor through seven days; a separately evidenced session deadline can add
one wake 60 seconds before it. Never extrapolate a deadline from a percentage.

## Owner enrollment

1. Personally verify that the account is an individual Pro, Max or Ultra subscription, not a
   Team, enterprise, API, token or gateway account. Authentication status cannot prove the plan.
2. In the exact Claude session, identify its session ID and verify the active organization UUID
   from the account's own settings or `claude auth status --json`. Check that both refer to the
   same account; the reported `orgId` and `apiProvider` fields are corroboration, not documented
   plan evidence. Do not paste auth output into a hook.
3. Observe `rate_limits.five_hour.resets_at` in that session's status-line input, and record the
   observation time and reset as epoch seconds. The [status-line documentation](https://code.claude.com/docs/en/statusline)
   was checked on 2026-12-13 for this field and its epoch-seconds unit. It does not bind that field
   to an account ID or provide a session exhaustion deadline; confirm
   the account and the five-hour window yourself. Do not substitute a generic rate-limit message.
   To observe only those fields, temporarily set the documented status-line command to:

   ```bash
   jq -c '{session_id, observed_at: (now | floor), rate_limits: {five_hour: {resets_at: .rate_limits.five_hour.resets_at}}}'
   ```

   Read its output in that session; if `resets_at` is absent or null, stop enrollment rather than
   guessing. Ignore everything else and do not store the raw status-line input. Remove or restore the previous status-line command afterward. The reset renderer was
   inspected in the installed Claude binary; a live StopFailure event remains unverified.
4. Run the capture hook's owner control, using the installed hook path:

   ```bash
   python3 "$CAPTURE_HOOK" enroll --session-id "$SESSION_ID" --org-id "$ORG_UUID" \
     --plan Pro --observed-at "$OBSERVED_EPOCH" --reset-at "$RESET_EPOCH"
   ```

   Use `Max` or `Ultra` only when personally verified. Add `--deadline EPOCH` only for a genuinely
   evidenced future exhaustion deadline for this exact session, observed at the same time. The
   record stores a hash of the organization, not the UUID; it is private and local.
5. By default, arm the exact session without either reset flag to keep the independent generic
   hourly wake alongside the quota grid. Enrollment expires after five minutes, including at
   delivery; repeat the observation and enrollment before a later fire or it will refuse quota
   delivery. The independent hourly wake remains available when quota evidence expires. Revoke with
   `python3 "$CAPTURE_HOOK" revoke-evidence --session-id "$SESSION_ID"`.

The optional Claude `session-wake` StopFailure hook refreshes only quota slots of an existing arm;
it leaves the generic timer untouched and passes no event text. It needs the setup-provided absolute
shim argument: refresh existing hook registrations through setup. Both hooks require the hook's
session environment ID to match the event. The locally observed five-hour message must match the
enrolled reset in its explicit time zone to minute precision. The [documented StopFailure event](https://code.claude.com/docs/en/hooks#stopfailure),
checked on 2026-12-13, has optional `error_details` but does not promise this locally observed
message format, so matching and capture are not guaranteed.

A freshly observed window remains eligible for delivery through one minute after its reset, never
beyond the five-minute freshness limit. The record does not create evidence for a subsequent window;
observe and enroll it separately. Recheck of live auth and fresh enrollment is required at delivery.

Legacy reset-derived or indistinguishable quota-capable jobs must be neutralized without deleting
unrelated artifacts; preserve an independent generic wake where safely possible. The current
refresh and fire paths attempt to disable an unverified quota timer; a fire can require refresh to
restore the generic timer. If cleanup fails or its result is uncertain, report that the old timer
may still fire, not that suppression succeeded. Do not hand-edit state or units. External
companions need separate owner-controlled cleanup; see `companion.md`.
