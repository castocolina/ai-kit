# Respect disabled classification and verify wake recovery prerequisites

- D8-1: Document registration, affirmative personal hook setting, separate one-shot consent, layered status and its limits; strengthen capture eval and assertions.
- D8-2: Replace first-arm rollback `disarm` advice with an exact-name read-only user scheduler check; retain the warning and require owner follow-up when the result is missing, unsafe or inconclusive.
- D8-3: Direct timer-resumed sessions to read the named state and its refs without editing them.
- D8-4: Date the status-line field and epoch-seconds check; stop enrollment when the reset is absent.
- D8-5: Date the StopFailure schema check and distinguish optional `error_details` from the locally observed, unguaranteed format.
- D4-1, D5-1, D7-1: Clarify the host-exit trigger and companion reference trigger; add overlapping trigger examples.

The round's skill digest is stale by design until the next judge loop. No fix commit was created in this pass. Tests and host commands were not run, as requested.
