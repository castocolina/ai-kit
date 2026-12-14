---
name: ai-kit-session-wake
description: "Use when unattended work needs to resume the exact session after its host process exits, a host reports its own usage limit or reset, or the owner asks about session wake status, cleanup, reconnect, private capture or platform support. A still-running host is not resumed. Not for cross-AI subprocess limits (ai-kit-cross-ai's hard tier)."
---

# ai-kit-session-wake

Arms one wake per session. A wake is a systemd user timer (Linux) that runs the host's resume
command with the recorded session id, so a session whose host process has exited continues where
it stopped. If the host process is still alive at a fire, the timer only logs it and the fire
still counts toward the cap (see "The wake cap"). The shim is `ai-kit-session-wake.py` beside
this file; it needs the sibling `ai-kit-spec-review` skill installed beside it (exit 2 names it
when missing).

**Never fail the run on the wake.** Every refusal or missing primitive is relayed, and the run
goes on without a wake.

## NEVER

- **Never arm, `done` or `disarm` from a cross-AI child.** Code refuses `arm` when
  `AI_KIT_CROSS_AI_CHILD` is set to a value other than `0` or a `cross-ai.mjs` ancestor exists.
  Only the orchestrating session arms its wake.
- **Never call `done` or `disarm` from a subagent.** Only the orchestrating session does that.
  Nothing detects a subagent by its environment or process tree, so this rule is enforced by this
  text alone. This is a stated residual risk: a subagent that runs `done` disarms the wake early.
  It never causes a wrong resume.
- **Never resume "most recent".** Every wake names one session id.
- **Never guess a session id.** Do not take the newest session file as this session's id.
- **Never hand-edit the systemd units or the state files.** Use `arm`, `done` and `disarm`;
  they keep state and units consistent.
- **Never guess a host pid.** Pass `--pid` only with the pid the host itself reports.
- **Never switch harness, provider or model** when a wake resumes: the resume replays the
  recorded host command for that session id, and a route change is the owner's call.
- **Never run `fire` by hand.** It is the timer's own entry point; one `fire` resumes the
  recorded session id once.

## Resolve the shim

Take the first existing candidate, in one `Bash` call (candidate 1 is where the executor skills
look):

```bash
for d in "$(dirname "<absolute path to THIS SKILL.md>")" \
         "${CLAUDE_PLUGIN_ROOT:+$CLAUDE_PLUGIN_ROOT/skills/ai-kit-session-wake}" \
         "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills/ai-kit-session-wake" \
         "${PI_CODING_AGENT_DIR:-$HOME/.pi/agent}/skills/ai-kit-session-wake"; do
  [ -n "$d" ] && [ -f "$d/ai-kit-session-wake.py" ] && { SHIM="$d/ai-kit-session-wake.py"; break; }
done
[ -n "$SHIM" ] || { echo "ai-kit-session-wake: shim not found; no wake, continue the run"; exit 1; }
printf 'SHIM=%s\n' "$SHIM"
```

On `shim not found`, relay that line and continue without a wake. Otherwise record the
printed `SHIM=` line as a literal value and use `python3 "$SHIM" <subcommand>` in every later
call. Each `Bash` call starts a fresh shell, so re-substitute the value.

## Arm

Arm by hand only when no executor does. A manual arm makes you own its `done`: an
executor that later arms the same session sees `refreshed`, treats the wake as not its own and
never closes it. A session resumed by its wake follows the resume prompt: it re-runs `arm` (a
`refreshed`) and runs `done` itself when nothing remains. On pi, opencode and codex (the resume
env scrubs `CODEX_THREAD_ID`) the resumed session has no session variable: it reads `host` and
`session_id` from the wake state file the resume prompt names and passes them as `--host` and
`--session-id` to `arm` and `done`.

Find the session id first:

- **claude**: nothing to pass. The shim reads `CLAUDE_CODE_SESSION_ID` and `CLAUDE_PID`.
- **pi**: pass `--session-id <id>` with this session's exact id. pi exposes no verified session
  variable. Use only an id the owner gave you, the host printed, or (in a resumed session) the
  wake state file the resume prompt names.
- **opencode**: pass `--session-id <id>`, same rule as pi.
- **codex**: the shim reads `CODEX_THREAD_ID` when `--session-id` is absent; that source and the
  codex resume command are unverified.

```bash
python3 "$SHIM" arm [--session-id "<id>"] [--pid <host pid>] [--ref "<state file>"]...
```

Pass `--ref` for each state file this run owns, so the resumed session reads them. For `--pid`,
`--permission-mode` (claude-only) and `--only-if-armed`, or when `arm` refuses with `pass --pid`,
load `references/arm-options.md`; do NOT load it for a plain `arm`.

Relay every line `arm` prints, at the certainty it carries, in particular:

- `armed <host>-<id>` or `refreshed <host>-<id>`, the `wrote` and `systemctl creates` lines.
- `resume argv: ... (verified: ...)` or `(unverified: ...)`.
- `host pid: <pid> (unverified: nearest ancestor ...)`, when the pid came from the scan.
- `permission_mode: ...`, `primitive: ... (unverified: ...)` and `companion: ...`.
- Any reset refusal, unsafe cleanup failure, or inferred reset line, without treating a printed
  companion instruction as authorization to create a job.
- `warning: linger is off` (the wake stops at logout) or `linger: unknown`.

One outcome per exit code:

- 0: armed, refreshed, or nothing to refresh. A reset refusal is not a reset-timed wake; report
  the actual generic timer result, not a promised wake after the reset.
- 2: refused, the run goes on. Relay the stderr line. MANDATORY on exit 2: load
  `references/arm-exit-codes.md` to tell a refusal before any write from a failed timer step
  (first arm and refresh differ), an invalid state, or a post-arm quota scheduling failure. The follow-ups are continue, `status`,
  `disarm` (plus one re-`arm` after an invalid state), or the read-only exact timer scheduler check
  for a failed first-arm rollback. Do NOT load it for exit 0 or 3.
- 3: no surviving primitive (cursor, or no systemd user manager). Relay it and continue; the
  printed in-session fallback dies with the process, so do not count it as a wake.

`done` and `disarm` also exit 2 when no session id resolves or the host is unknown (for example
on pi without `--session-id`); relay it and continue.

### Generic wake and the attempt ceiling

The generic hourly wake is independent of quota. It gives up after 24 counted fires
(`wakes: n/24`): a safety ceiling on wake attempts, **not** a subscription quota. Fires at or
after the first wake time count even when the host is alive or another resume is running. A
refresh keeps the count; `disarm` then `arm` resets it. The 24th is the last. To explain a count,
a `gave up` notice, or cleanup blocking, load `references/wake-cap.md`; do not load it for routine
arm, status, or cleanup.

If the host has exited, a fire may resume the exact session after liveness, session and lock
checks. If it is alive, the fire logs only; do not claim a live usage-limit stall is covered.

### Quota, reconnect and capture

A reset line, 429, host name or timestamp alone is not account evidence. `--reset-text` and
`--reset-at` do not prove a personal subscription and matching personal-window evidence; the same
approved window must be confirmed again at arm, refresh and fire. Enterprise, API, mixed, stale,
contradictory and unknown evidence deny quota work. An owner can enroll an exact Claude session
using a personally verified individual plan and current five-hour reset; live authentication must
corroborate the attested organization. Enrollment is fresh for five minutes, including at delivery:
a later timer needs fresh enrollment or it refuses delivery. The first window anchor is stored
immutably for seven days; an evidenced session deadline uses a 60-second margin. There is no native
guarded companion. For the required owner steps and limitations, see `references/reset-time.md`.

**Never create an in-session quota job.** No fire-time guard is verified. A printed companion
line is not authorization. Load `references/companion.md` when older or synthetic output proposes
one, or the owner asks about an existing companion or its cleanup.

`watch-network` is a separate foreground opt-in, not a quota setting:

```bash
python3 "$SHIM" watch-network --interface IFACE [--host <host> --session-id <id>]
```

First establish the exact-session hourly wake, then start the watch before the expected reconnect.
It does not arm a wake: an observed down-to-up transition requests a guarded fire for the existing
arm, subject to its timing, liveness, session and lock checks. Starting after reconnection does not
replay the transition. Unknown link states are unsupported. Ctrl-C or the watch ending revokes it.
Link state is not internet or VPN reachability. Do not start it for an unnamed interface or invent
another reconnect command. For a reconnect request, load `references/optional-recovery.md`.

Private capture is a separate one-shot off-by-default Claude `StopFailure` hook, `wake-capture`,
not a shim subcommand. It requires three separate owner steps: register it in the setup wizard or
with `python3 tools/setup.py install --headless --with-hooks=wake-capture:claude`, set personal
`[hooks.enabled]` `wake-capture = true`, and grant one-shot consent with
`python3 tools/hooks/claude_wake_capture.py enable`. A project can still disable it. Check wiring
and the layered setting with `python3 tools/setup.py hooks status`, but its `on` does not prove the
personal setting or that the hook fired. The same capture control offers `revoke` and `location`.
A successful capture writes one `capture.json` of structural field-presence booleans under the XDG
state `session-wake/capture` directory. Raw values are never stored. Capture requires fresh independent enrollment, the same exact session, and a supported five-hour
reset message matching the enrolled reset to the minute. The event format is locally observed,
not an official structured reset contract. The `session-wake` hook refreshes quota slots for an
existing arm only; it never changes the independent generic timer or forwards event text. Existing
hook registrations need their setup-provided shim argument refreshed; see `references/reset-time.md`. For a capture request, load
`references/optional-recovery.md`.

### Notices and macOS

`give_up` prints a bounded notice and requests a Linux desktop notification. The body is the
host, a shortened session id, a closed reason, a checked store/session status and a validated
log route. Display is unconfirmed. `arm` calls the Darwin refusal before any scheduler write, so
macOS does not arm. Both paths are verified with a fake platform only. Do not claim a real Mac
or a live notifier was checked. See `references/unverified.md`.

## Done and disarm

When the orchestrating session finishes its work, run `done` for a wake you own. Run `disarm` to
remove a wake you no longer want:

```bash
python3 "$SHIM" done [--host <host>] [--session-id <id>]
python3 "$SHIM" disarm [--host <host>] [--session-id <id>]
```

- `done` never blocks. With nothing armed it prints `nothing armed; no done marker written`. With
  no resume running it writes the done marker and removes the wake at once; while a resume runs
  it prints `a wake resume is running; it disarms when the resume exits`. A first `arm` clears a
  stale done marker.
- `disarm` waits for a running resume to finish (a resume may run up to 4 hours, so it can block
  that long; while a resume runs, prefer `done`), then removes everything.
- Inside a resumed wake, both only write the marker, and the resume's own finish step removes the
  wake.

A subagent must not call either (see NEVER).

## Status and matrix

```bash
python3 "$SHIM" status [--host <host> --session-id <id>]
python3 "$SHIM" matrix [--json]
```

`status` takes both `--host` and `--session-id`, or neither (then it lists every wake); one
without the other exits 2. `matrix` lists each host's wake primitive with its evidence
label; `--json` is a stable machine-readable contract.

## Unverified

Reboot survival, the first timer fire resuming the session, in-wake `done` removal, auth after a
reboot, the reverse-engineered session layouts and the StopFailure payload are not verified on
this machine. Before claiming any of them works, load `references/unverified.md`; do NOT load it
otherwise.

## Relation to ai-kit-cross-ai

This skill is separate from ai-kit-cross-ai's hard tier. Its state lives in its own files under `${XDG_STATE_HOME:-$HOME/.local/state}/ai-kit/session-wake`. Use `status` for routine inspection; never hand-edit state. When resumed by a timer, read the exact wake state path named in the resume prompt and every file listed in its `refs` as read-only inputs; `status` does not show `refs`. After a
resume, the agent continues a pending cross-AI hard-tier wait from that wait's own state file
(cycle and due_at). It never restarts the wait at cycle 0; the resume prompt says so.
