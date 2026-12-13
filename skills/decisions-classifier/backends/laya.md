# Backend: laya (local)

`laya` is the System One server from the llm-env stack: a Jev checkpoint, local by default. It is
the ladder's first rung; on loopback no consent is needed and no data leaves the machine.

## Endpoint and activation

- Default `http://127.0.0.1:8010/v1/systemone`; the probe is `GET /health` on the same origin, whose body also gives the version when the server exposes one, then `GET /openapi.json` for the fingerprint (`reference.md`, `## Records and learning`).
- The address comes from `[jev] laya_url` in ai-kit's `config.toml` (project over user; `reference.md`, `## Settings`), with `JEV_LAYA_URL` / `AI_KIT_LAYA_URL` as session overrides; any host and port. A host off loopback counts as remote: `consent grant laya --host <approved-host>` records that host before anything is sent. The legacy `JEV_API_URL` counts only when it is itself loopback.
- Activation line:
  `JEV_BACKEND=laya JEV_LAYA_URL=http://127.0.0.1:<port> GSD_PATH_JEV_TIMEOUT_SECONDS=20`
- `LAYA_API_KEY` is an optional bearer; Whether the running Laya requires auth is not checked here: if requests come back 401 or 403, set the bearer the server expects. It never crosses plain http to a host off loopback: such a row reports `insecure_url` until the address uses https.
- `JEV_LAYA_MODEL` pins the request model (default `jev-1`; responses fullmatch `laya-*`).

## One item per request

Laya reads the **whole `state`** for every question, so several items in one call bleed their
contexts into each other. Measured example (2026-10-10): a pricing question's winning option
went from billing 0.46 (alone) to 0.86 once a billing item rode along in the same call. The
client already sends one request per item on this row and puts only that item in each
`state.items`; never wrap several items into one Laya call yourself.

## Answer shape specifics

- Probabilities are rounded to 4 decimals, so a 3-way sum can be 0.9999 (the client tolerates
  2e-2 of drift overall).
- `answer_confidence` summarizes how peaked the distribution is; it is not calibrated, and
  `top` — not `confidence` — is what `needs_fallback` compares against the row's threshold.
- A state over the row's 2000-character guard is force-flagged (`needs_fallback: true`)
  without a request being trusted. Inside Laya's own limits, the checkpoint's token window
  truncates the state silently unless the server reports `usage.truncated`;
  `LAYA_JEV_STRICT=1` hides those fields, which is why the client keeps its own size guard.
  The window depends on the checkpoint and the server's settings, so this skill relies on no
  figure for it (the capability matrix keeps "512/1024 tokens" only as its 2026-10-18 source
  note): the laya README on PyPI (laya 0.5.10, read 2026-12-01) says the multilingual
  checkpoint "ships with a 1,024-token limit" that `max_len` can raise. Read the running
  server's configuration, or `usage` in a response, before relying on a size. The 2,000-character
  guard is ai-kit's own and does not depend on that window.
  The laya 0.4.2 server source refuses a state over 50,000 characters with `413`
  (`MAX_STATE_CHARS = 50000` in
  `https://github.com/NandhaKishorM/laya/blob/v0.4.2/laya/serve.py`, read 2026-12-01); check the
  running release before relying on that cap.
- Threshold: the row's `min_confidence` is a conservative retained default, kept by the 32-case
  calibration (`## Calibration record (2026-11-15, ...)`); `JEV_MIN_CONFIDENCE` overrides it for one call.

## Errors

| Failure | Client action |
| --- | --- |
| 503 (+ `Retry-After`) | retry, at most 2, capped wait, then escalate |
| 400 / 413 / 422 | final `caller_error:http_<code>` for that item — a caller bug fails remotely too, so it never escalates |
| any other status (401/403, 404, 429, other 4xx, other 5xx) | escalate with `http_<code>` to the next rung, or the item error on an explicit backend |
| network failure | escalate with `network_error`, the same way |
| an answer that fails validation | escalate with `invalid_response`, the same way |

Never retry blindly: fix the cause (input, timeout, server down) or reason the item yourself.

## Measured figures (2026-10-12, llm-env check-server)

choice/noul/score all `verified-live`; ~12 ms per call on the dGPU; idle unload after 600 s.

## Calibration and its limit

A confident Laya answer is not proven accurate: the 2026-11-15 calibration (32 cases) found 50% of its confident answers right (`## Calibration record (2026-11-15, ...)`). Treat a confident answer as one input to your own check, never as a verdict. The running Laya version is the owner's; this skill measures it and never upgrades it. How to run it: `reference.md`, `## Calibration how-to`.

## Laya's MCP server (not on the decision path)

Laya's official MCP server stays outside jev's decision path: it would bypass the one-item-per-call rule, the size guard, the thresholds, the receipts and the answer log (decision of 2026-11-07, kept 2026-11-14). At most it is an operator's diagnostic tool; this skill never registers it.

## Calibration record (2026-11-15, Laya fp:f46ef21b10a1)

- Date: 2026-11-15.
- Laya host: 127.0.0.1 (the default address; no `[jev] laya_url` set).
- Version: not exposed by the server and not set in `[jev] laya_version`; fingerprint `f46ef21b10a1`.
- Checkpoint revision: `english` 55cf4c4ebb4ebe31b2550e8bdf3bd21b99753851.
- n: 32 labelled cases.
- Accuracy: 0.56.
- Confident-answer accuracy (`accuracy_when_not_fallback`): 50%.
- Fallback rate: 0.69 (22 of 32 answers fell back).
- The row's `min_confidence`: 0.7.
- Floor: `--calibrate` proposes a threshold only when it keeps at least 0.95 accuracy on at least max(10, 30% of n) cases; its proposal: null (no qualifying threshold).
- `min_confidence` changed: no (0.7 kept).
- No upgrade step: this is the version the owner runs at the configured address.
- The raw run stayed in a scratch folder and is not kept.

## Laya eval object (live, 2026-10-23)

32 labelled cases through `screen()` on this machine (each saved case carrying its own
`needs_fallback` and `backend`; the `forced` flag was added later): metrics line
`{"accuracy": 0.5555555555555556, "accuracy_when_not_fallback": 0.5, "backend": "laya",
"fallback_rate": 0.6875, "n": 32}`; `repeat_max_prob_diff` 0.0, `vague_alone_top` 0.4624.
`--calibrate` proposed **null**: no threshold in 0.50–0.95 keeps >= 0.95 accuracy on
>= max(10, 30% of n) cases (even confident answers score 0.5 on these make-target criteria),
so the conservative `min_confidence` **0.7 stays**. For comparison, the v3 0.6 default came
from synthetic rows, not from these measurements.

## Starting it

On the owner's machine (llm-env stack, as set up by 2026-10-12): `make start` in the llm-env repo
with `system_one.enabled: true` in `models.yml`; another setup starts Laya its own way. Check
with `curl -sf http://127.0.0.1:8010/health`.
