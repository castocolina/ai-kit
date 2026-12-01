# Backend: typesafe (remote, consent required)

TypeSafe's direct Jev API. A remote row: it runs only with consent, and everything you send
leaves the machine. A recorded `consent grant typesafe` opens it for every call; a session
`JEV_ALLOW_REMOTE` naming it opens direct screen calls and `--probe` calls only, because `ladder`
(also with `--second-opinion`) drops that variable from its child. Record the grant only after the
user approves a lasting one; with consent for this session only, use a direct screen call or decide
yourself.

## Endpoint, models, keys

- URL: `POST https://api.typesafe.ai/v1/systemone` (override `JEV_TYPESAFE_URL`, which must be
  `https`: any other URL is refused as `insecure_url`); the probe is a bearer `GET /v1/models`
  on the same origin — it checks the key before any question is sent.
- Request model: `jev-latest`. **The alias moves** when a new release ships:
  `jev-latest` and `jev-preview` both point to `jev-1.14.0` (docs.typesafe.ai/models.md, checked
  2026-12-01). Versioned request ids are documented but not live-tested here; pin one with
  `JEV_TYPESAFE_MODEL` if you need a fixed id. Responses fullmatch `jev-<version>` (`jev-1.13.0`,
  `jev-1.14.0`, `jev-1.14.0-preview`): the response names the versioned id that answered,
  whatever alias was asked for.
- Key sources, in order: `TYPESAFE_API_KEY`, `JEV_API_KEY`, the first line of the file
  `JEV_API_KEY_FILE` names, a `TYPESAFE_API_KEY=` or `JEV_API_KEY=` line in
  `${XDG_CONFIG_HOME:-~/.config}/ai-kit/secrets.env`, then the first line of
  `${XDG_STATE_HOME:-~/.local/state}/typesafe/api_key`, and last a `TYPESAFE_API_KEY` or
  `JEV_API_KEY` line in `~/.mycreds` (parsed line by line, never `source`d). Every file must be 0600 — a group- or
  world-readable one is refused. Non-interactive agent shells do not inherit login-shell
  exports, so the file sources are the ones that work there; export a variable only for the
  session, after the user consented.

## Behaviour

- Batching: one request whose `state` holds every item (no per-question channel contamination
  observed — `verified-live`, todo notes 2026-10-13/14). Probabilities are rounded to
  2 decimals (a 3-way sum can be 0.99).
- Images and `box` are documented (1.14; images header, PNG/JPEG, 280–1568 px, 16 MiB/file,
  32 MiB/request) but this client has no builder: such items return `unsupported_feature`.
- Long context: 64k per request / 32k per question documented; the
  `TypeSafe-Danger-Zone-Long-Context: true` header raises both to 262k (not built here).

## Errors

| Failure | Client action |
| --- | --- |
| 401 / 403 | escalate + `unauthorized` (the key is wrong) |
| 503 (+ `Retry-After`) | retry, at most 2, then escalate |
| 402 | next model id; there is none here and no rung after TypeSafe, so the item ends with `http_402`, or keeps a low local answer it already holds (`needs_fallback`) |
| 400 / 404 / 413 / 422 | final `caller_error:http_<code>` for that item |
| other 4xx (429 included) | escalate with `http_<code>`; there is no rung after TypeSafe, so the item ends with that error |

## Consent

Questions go to `api.typesafe.ai`; **retention terms unverified** — the grant announcement says
exactly that and promises nothing about deletion or storage. Revoke any time with
`consent revoke typesafe`.

## New model ids

A versioned model id this skill has not recorded is noted locally after the answer log and documented from the official docs at the next probe (`reference.md`, `## Records and learning`); the note never sends anything.
