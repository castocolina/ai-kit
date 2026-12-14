# `arm` exit 2: which kind, which action

MANDATORY when `arm` exits 2. Do NOT load it for exit 0 or 3, or for `status`, `done` or `disarm`.

Relay the stderr line first. Then match it to one row; the action column is the only follow-up,
and it is one of: continue the run, run `status`, run `disarm` (plus one re-`arm` after an invalid
state), or check the exact timer in the user scheduler after a failed first-arm rollback. The run goes on in every
case (never fail the run on the wake).

| stderr contains | kind | wake state afterwards | action |
|---|---|---|---|
| `systemctl daemon-reload failed`, `restart ... failed` or `enable --now ... failed`, with `previous wake restored` | timer step failed on a refresh | the old wake is unchanged | continue |
| the same, with `rollback failed: ...` on a refresh | timer step failed on a refresh | uncertain (state, units or timer may differ from before) | `status` |
| the same, nothing after the failure, on a first arm | timer step failed on a first arm | rolled back, no wake | continue |
| the same, with `rollback failed: ...` on a first arm | timer step failed on a first arm | files deleted, but the timer may still be enabled or running in systemd, or the daemon state stale; suppression unconfirmed | check the exact timer in the user scheduler below; report risk |
| `invalid state (...); run disarm first` | recorded state unreadable or mismatched | no usable wake | `disarm`, then `arm` once |
| `unsafe quota timer cleanup failed` | cleanup failed | old timer may still fire; suppression is unconfirmed | report the risk; use `status` or `disarm` |
| `quota schedule failed`, with `generic timer armed` on stdout | quota scheduling failed after generic arm | generic timer armed; quota scheduling failed | report both separately; continue without implying retry or disarm |
| other explicit refusal before writing (no session id, cross-AI child, `pass --pid`, unknown host, missing session or CLI, invalid `--permission-mode`, missing sibling skill) | refused before any write | no new wake; a pre-existing wake may remain | continue; retry only with a value the host or owner gave |
| other error or unclear rollback | unknown | do not assume a safe state | report uncertainty; use `status` or `disarm` |

For the first-arm `rollback failed` row, derive the exact timer name from the known host and exact
session ID: `ai-kit-session-wake-<host>-<session-id>.timer`. Read the user scheduler directly:

```bash
systemctl --user show "ai-kit-session-wake-<host>-<session-id>.timer" --property=LoadState --property=ActiveState --property=UnitFileState
```

Substitute the actual host and exact ID, not guessed values. Report the output and original rollback
warning. A missing or inaccessible user manager, an absent/not-found unit, missing properties, an
error, or any inconclusive result does not establish suppression: preserve the warning and require
owner follow-up. An active or enabled timer also requires owner follow-up. Only a successful,
unambiguous scheduler report that it is inactive and disabled can establish those states at the
moment of the check; it does not prove future suppression. Do not hand-edit units or invent a cleanup
command. `status` may omit the timer when state is missing, and `disarm` can say `nothing to disarm`
without contacting systemd when both state and unit file are absent; neither proves suppression.

A first arm has no wake recorded yet, so a failed one deletes every file it wrote. A refresh
replaces an existing wake, so a failed one restores the previous state and units and deletes
nothing.

`done` and `disarm` also exit 2 when no session id can be resolved or the host is unknown (for
example on pi without `--session-id`); relay it and continue.
