# Optional reconnect and private capture

## Reconnect

`watch-network` is off until the owner starts it. It is foreground only and independent of quota.

```bash
python3 "$SHIM" watch-network --interface IFACE [--host <host> --session-id <id>]
```

`--interface` is required. First establish the exact-session hourly wake and start the watch
before the expected reconnect. The watch does not arm a wake or create a quota timer: an observed
down-to-up transition requests a guarded fire for the existing arm, subject to its timing,
liveness, session and lock checks. Starting after reconnection does not replay that transition.
It reads only that interface's local link state. Unknown, any other value, and a missing interface
are unsupported and are not treated as connected or disconnected. Ctrl-C, or the watch ending for
any other reason, revokes it. A restart does not remember a previous disconnect.

Link state is not internet connectivity and not VPN reachability, even when the interface name
is a VPN device. No remote probes, traffic inspection, generic connectivity inference, privileges,
VPN control or extra commands. Do not invent another reconnect CLI.

## One-shot capture

`wake-capture` is a separate Claude Code `StopFailure` hook (`rate_limit`), off by default. It is
not a shim subcommand and not the `session-wake` hook.

Relative `tools/` paths below are relative to the ai-kit checkout. When running from another
session project, use the resolved absolute script paths; run the status command with the session
project as the current directory.

The owner must complete all three separate prerequisites:

1. Register it in the setup wizard or with
   `python3 tools/setup.py install --headless --with-hooks=wake-capture:claude`.
   Headless registration can skip when the Claude config directory is absent; check wiring below.
2. Set `wake-capture = true` in `[hooks.enabled]` in the personal
   `${XDG_CONFIG_HOME:-$HOME/.config}/ai-kit/config.toml`. An unset, blank or relative
   `XDG_CONFIG_HOME` falls back to `$HOME/.config`; `HOME` must then be absolute.
   A project setting alone cannot authorize capture; a project can still disable it.
3. Grant one-shot consent with `python3 tools/hooks/claude_wake_capture.py enable`.

Run `python3 tools/setup.py hooks status` from the session's project to check wiring and the
layered setting. `on` does not prove the personal setting is affirmative or that the host fired
the hook; verify the personal setting separately. The owner consent controls in
`python3 tools/hooks/claude_wake_capture.py` are:

- `enable` creates the private capture directory and writes `capture.enabled`.
- `revoke` removes that consent. It does not delete an already saved record.
- `location` prints the directory:
  `${XDG_STATE_HOME:-$HOME/.local/state}/ai-kit/session-wake/capture`.

A capture writes at most one atomic private `capture.json` of allowlisted structural
field-presence booleans. Unknown keys are discarded. Raw values, identifiers, paths, tokens,
transcripts and exception text are not stored or printed. Delete `capture.json` before enabling
another capture.

Capture requires fresh exact-session owner enrollment and a locally observed five-hour reset
message matching the enrolled reset to the minute. Enrollment corroborates first-party Claude
authentication, including a `subscriptionType` matching the enrolled plan; this provider
corroboration is not independent billing proof. The documented event has no structured reset
field. See `reset-time.md` for enrollment. The separate `session-wake` hook refreshes quota slots
only for an existing arm and never changes its generic timer or forwards event text.
