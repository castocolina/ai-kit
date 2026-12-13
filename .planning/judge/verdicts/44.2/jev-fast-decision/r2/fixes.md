# Loop 44.2 round 2 fixes: jev-fast-decision

Round 2 below A (referee-one B 89.6 with 2 high; native Opus high A 93.6 with no high), so every finding is
fixed or refuted before round 3 (D-03). SKILL.md stays at 499 body words; the description at 493
characters. Refutation runs: `python3 -B tmp/judge-44.2/jev/refute_jev.py`, output in
`tmp/judge-44.2/jev/refute_out_r2.txt`.

referee-one:
- D8-1 (high, reference.md:263): code fix. Under `--skip-local` the consent candidates are the remote rows
  only (`_keyed_remotes(remote_only)`, `_Run.remote_only`), so an off-loopback Laya is never offered for a
  second opinion; test `test_skip_local_never_offers_an_off_loopback_laya`. Second opinion text says so.
- D8-2 (high, reference.md:158): the calibration how-to states the disabled branch (prints
  `{"status": "disabled"}`, exits 0, writes nothing) and checks the metrics line and file before step 3.
- D8-3 (medium, reference.md:40): the screen example uses forty zeros literally and says when to put
  `git rev-parse HEAD` there and to replace `<skill-dir>`.
- D8-4 (medium, SKILL.md:8): `compatibility: "Requires Python 3.11 or newer ..."` (the client uses
  `datetime.UTC`); the field is in the pinned Agent Skills specification.
- D8-5 (medium, reference.md:259): Ladder output documents `#<stdin index>` keys and `items[order[i]]`.
- D7-1 (medium, evals.json:140): the one-consultation eval accepts a declined or failed advisor call (no
  retry, own reasoning with the reason).
- D5-1 (medium, SKILL.md:27): `## Writing an item` is read with `## Request shape` before a screen call.
- D3-1 (low, SKILL.md:46): the NEVER line says the answer log keeps instructions.
- D6-1 (medium, SKILL.md:33): refuted by the run (506 body words, `test_doc_body_words` fails); the
  transcript rule is reference.md `## Low answers and the host advisor tool`, which the low-rule line sends
  the agent to before consulting, and the eval edge-sensitive-transcript-no-advisor tests it.

native Opus high:
- D8-1 (medium, reference.md:216): `ladder` refuses a `box` item with `bad_type` and an image item with
  `unknown_key`.
- D5-1 (medium), D3-1 (low): as referee-one D5-1 and D3-1.
- D2-1 (low, SKILL.md:33): the low rule is split into its gate and two sub-steps (same words; the
  CALL_CLAUSE line is kept whole).
- D4-1 (low, SKILL.md:3): refuted by the run: the proposed description is over 500 characters and
  `test_doc_frontmatter` fails.
