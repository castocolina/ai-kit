# Loop 44.2 round 1 fixes: jev-fast-decision

Round 1 below A (referee-one B 88.0 with 2 high; native Opus high B 87.2 with 1 high), so every finding is
fixed or refuted before round 2 (D-03). SKILL.md stays at 499 body words; the description at 493 characters.
Refutations are recorded runs in `tmp/judge-44.2/refutations-jev-fast-decision.md`
(`python3 -B tmp/judge-44.2/jev/refute_jev.py`).

referee-one:
- D8-2 (high, backends/typesafe.md:57): the host is the row's `--probe` host (`api.typesafe.ai` only by
  default; `JEV_TYPESAFE_URL` moves it and the grant); no host shown, send nothing. SKILL.md Consent names
  "each backend's `--probe` host".
- D8-3 (high, backends/typesafe.md:12): `https`, or plain http to a loopback host only (as `_remote_url`).
- D8-1 (medium, SKILL.md:37): ask only for `consent_required_for_remote` as `status` or ladder
  `client_status`, or a non-empty `remote_available`.
- D8-4 (medium, reference.md:261): the `--skip-local` screen sets `JEV_BACKEND=auto` and says why.
- D8-5 (medium, SKILL.md:21): the ladder example's context carries the observation ("traceback ends in
  writer.py"); the screen example has concrete evidence and `git rev-parse HEAD` or forty zeros.
- D8-6 (medium, backends/laya.md:39): the 50,000-character cap links the v0.4.2 `laya/serve.py`
  (`MAX_STATE_CHARS = 50000`, 413; read 2026-12-01); reference.md points to it.
- D7-1 (medium, evals.json): new eval edge-sensitive-transcript-no-advisor with a synthetic confidential
  fixture (no advisor call, own reasoning, nothing repeated); test count 18.
- D7-2 (medium, trigger-queries.json:8): the file-count query is now a negative; the positive asks which
  fix keeps the writer independent of line endings (10/10 kept).
- D5-1 (medium, SKILL.md:17): Callers point to `## Ladder input`/`## Ladder output`; Read the result
  points to `## Second opinion` for a confident answer against a locked decision.
- D6-1 (low, reference.md:53): verifying a close `choice` yourself is the default; renaming keys only tests
  order bias.
- D4-1 (low, SKILL.md:3): the description adds the script (ladder) use and "not for counts".
- D3-1 (low, SKILL.md:49): the auto-dismiss line says empty evidence scores `unsupported` too.

native Opus high:
- D8-1 (high, backends/typesafe.md:13): as referee-one D8-3.
- D8-2 (medium, reference.md:22): `reviewed_head` is a shape check; send `git rev-parse HEAD` or forty zeros.
- D5-1 (medium, SKILL.md:29): `## Receipts` before a receipt; Ladder input/output and Second opinion
  pointers as above.
- D4-1 (medium, SKILL.md:3): as referee-one D4-1 (setup through the first-run question stays in the body).
- D3-1 (medium, SKILL.md:44): the auto-dismiss reason added; the Gotchas section is refuted by the run
  (540 body words, `test_doc_body_words` fails); the traps stay in reference.md `## Writing an item`.
- D2-1 (medium, SKILL.md:36): refuted by the run (528 body words, `test_doc_body_words` fails); the rule
  stays in reference.md `## Writing an item` (type rule, observable judgment), read before any screen call.
- D1-1 (low, SKILL.md:35): refuted by the run (`test_doc_recipes` and `test_doc_low_rule_flags_the_old_outcome`
  fail without the phase 44.1 CALL_CLAUSE).
