# Unverified

Load this before claiming any of these works, or when asked what is not verified. Do NOT load it
for routine `arm`, `status`, `done` or `disarm`.

Nothing below is verified on this machine:

- That a wake survives a reboot.
- That the first timer fire resumes the session.
- That a running resume removes the wake after an in-wake `done`.
- That auth still works after a reboot.
- The claude transcript layout (reverse-engineered), the pi and codex session-store layouts
  (reverse-engineered or from help text), and the shape of opencode's JSON session listing.
- The StopFailure hook payload.
- The codex session-id source (`CODEX_THREAD_ID`) and the codex resume command.
- Independent real-host proof of both personal subscription and matching personal window, and
  live quota capture. The default adapter conditionally accepts a fresh owner attestation for an
  exact Claude session, corroborated by live first-party authentication; it cannot independently
  verify billing or establish the window. See `reset-time.md` for enrollment and freshness limits.
  Synthetic trusted evidence is not live proof. A reset argument still needs that same window.
- A real local VPN or internet event. `watch-network` sees only an observed named-interface
  `up` or `down`.
- A real Mac and a live desktop notifier. `arm` refuses Darwin before any scheduler write, and
  `give_up` requests the Linux notice. Both are verified with a fake platform only.

`give_up` checks the store and session separately: found, session missing,
`session store not found at <redacted path>`, or check unavailable. The notice body is the host,
a shortened id and a closed reason, plus a validated and quoted `journalctl --user -u <service>`
only for Linux systemd; other routes are marked unavailable. It requests a 30-second desktop
expiration, with a five-second subprocess timeout; the desktop may override it. A successful
request means only display unconfirmed, not delivered. Missing notifier or bus, errors and
timeouts are nonfatal and do not change cleanup.
