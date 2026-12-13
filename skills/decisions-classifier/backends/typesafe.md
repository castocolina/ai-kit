# Backend: typesafe (remote, consent required)

TypeSafe's direct Jev API. A remote row: it runs only with consent, and everything you send
leaves the machine. A recorded `consent grant typesafe` opens it for every call; a session
`JEV_ALLOW_REMOTE` naming it together with `JEV_APPROVED_HOST` matching the approved host opens direct screen calls and `--probe` calls only, because `ladder`
(also with `--second-opinion`) drops that variable from its child. Record the grant only after the
user approves a lasting one; with consent for this session only, use a direct screen call or decide
yourself.

## Endpoint, models, keys

- URL: `POST https://api.typesafe.ai/v1/systemone` (override `JEV_TYPESAFE_URL`, which must be
  `https`, or plain http to a loopback host only, as for a local test stub; anything else is
  refused as `insecure_url`); the probe is a bearer `GET /v1/models`
  on the same origin — it checks the key before any question is sent.
- Request model: `jev-latest`. **The alias moves** when a new release ships:
  `jev-latest` and `jev-preview` both point to `jev-1.14.0` (docs.typesafe.ai/models.md, checked
  2026-12-01). Versioned request ids are documented but not live-tested here; pin one with
  `JEV_TYPESAFE_MODEL` if you need a fixed id. Responses fullmatch `jev-<version>` (`jev-1.13.0`,
  `jev-1.14.0`, `jev-1.14.0-preview`): the response names the versioned id that answered,
  whatever alias was asked for.
- Key sources, in order: `TYPESAFE_API_KEY`, `JEV_API_KEY`, the first non-empty line of the
  file `JEV_API_KEY_FILE` names, a `TYPESAFE_API_KEY=` or `JEV_API_KEY=` line in
  `${XDG_CONFIG_HOME:-~/.config}/ai-kit/secrets.env`, then the first non-empty line of
  `${XDG_STATE_HOME:-~/.local/state}/typesafe/api_key`, and last a `TYPESAFE_API_KEY` or
  `JEV_API_KEY` line in `~/.mycreds` (parsed line by line, never `source`d). Keep every file at 0600: the client refuses a
  file with any group or other permission bit (reason `world_readable`) and needs to read it, so an
  owner-only 0400 file also works. The environment is the documented way; an agent shell
  inherits it only if its shell had it when it started (the probe's `key_hint` says so), and
  the file sources cover a shell that did not. A key being set is never consent.

## Behaviour

- Batching: one request whose `state` holds every item (no per-question channel contamination
  observed — `verified-live`, todo notes 2026-10-13/14). Probabilities were rounded to
  2 decimals in those runs (a 3-way sum can be 0.99).
- Images and `box` are documented (1.14; images header, PNG/JPEG, 280–1568 px, 16 MiB/file,
  32 MiB/request; docs.typesafe.ai, read 2026-10-18) but this client has no builder: a screen
  call returns `unsupported_feature` for such items and `ladder` refuses them as `invalid_input`.
- Long context: 64k per request / 32k per question documented; the
  `TypeSafe-Danger-Zone-Long-Context: true` header raises both to 262k (not built here;
  docs.typesafe.ai/models.md, checked 2026-12-01).

## Errors

| Failure | Client action |
| --- | --- |
| 401 / 403 | escalate + `unauthorized` (the key is wrong) |
| 503 (+ `Retry-After`) | retry, at most 2, then escalate |
| 402 | next model id; there is none here and no rung after TypeSafe, so the item ends with `http_402`, or keeps a low local answer it already holds (`needs_fallback`) |
| 400 / 404 / 413 / 422 | final `caller_error:http_<code>` |
| other 4xx (429 included), other 5xx, network (`network_error`), an invalid answer (`invalid_response`) | escalate with that reason; there is no rung after TypeSafe, so the item ends with that error |

The row batches, so one failure hits every item of that request. In every row above, an item that
already holds a low Laya answer keeps it (still `needs_fallback`) instead of the error.

## Consent

Questions go to the row's host: `api.typesafe.ai` by default, or the host of `JEV_TYPESAFE_URL`
when it is set (a grant binds to that host). Name the host `--probe` prints in that row's `host`
when you ask, for session and lasting consent alike; with no host shown, send nothing. Set `JEV_APPROVED_HOST` to that approved host for a session screen. For an approved lasting grant use `consent grant typesafe --host <approved-host>` (or set `JEV_APPROVED_HOST`). A changed host requires fresh consent; the client checks the effective host before sending or recording a grant. Legacy unbound consent remains compatible only with the exact built-in HTTPS endpoint.
**Retention terms unverified** — the grant announcement says exactly that and promises nothing
about deletion or storage. Revoke any time with
`consent revoke typesafe`.

## New model ids

A versioned model id this skill has not recorded is noted locally after the answer log and documented from the official docs at the next probe (`reference.md`, `## Records and learning`); the note never sends anything.
