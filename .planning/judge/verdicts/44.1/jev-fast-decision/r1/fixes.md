# Loop 44.1 round 1 fixes: jev-fast-decision

Three high findings (referee-one; referee-three had none), fixed under the 3-or-fewer rule with no further round.
Fix scope note: two findings sit in `backends/typesafe.md`, the skill's own reference text (not code), so the fix
edits it beside `reference.md`.

- D8-1 (high, reference.md:49): the re-ask advice now says the client sends `choice` options in sorted key order, so
  reordering the map tests nothing; a close `choice` is checked by renaming the option keys so the sorted order
  changes (with the key mapping kept) or verified by the agent. File: `skills/jev-fast-decision/reference.md`.
- D8-2 (high, backends/typesafe.md:4): the consent line now says a recorded grant opens every call, while a session
  `JEV_ALLOW_REMOTE` opens direct `screen` and `--probe` only, because `ladder` (also `--second-opinion`) drops the
  variable from its child; a lasting grant is recorded only on the user's approval, else a direct `screen` or the
  agent decides. Same sentence added to the session-gate paragraph. Files: `skills/jev-fast-decision/backends/typesafe.md`,
  `skills/jev-fast-decision/reference.md`.
- D8-3 (high, backends/typesafe.md:44): the error table lists 400 / 404 / 413 / 422 as the final `caller_error`
  statuses and a new row for other 4xx (429 included): escalate with `http_<code>`, and with no rung after TypeSafe
  the item ends with that error. File: `skills/jev-fast-decision/backends/typesafe.md`.

Follow-up to the D8-2 fix (same finding, no new round): the client has no `screen` subcommand (its subcommands are
consent, ladder, detect and config), so the new sentences now say "direct screen calls and `--probe` calls" and "a
direct screen call" without backticks around screen. Files: `skills/jev-fast-decision/reference.md`,
`skills/jev-fast-decision/backends/typesafe.md`.
