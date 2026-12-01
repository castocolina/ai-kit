# Loop 44.2 round 1 fixes: ai-kit-spec-execute-superpowers

Round 1 (judged at 248bd39): referee-one B 88.8 (4 high), native Opus high B 88.8 (0 high). Below A, so
every finding is fixed (or refuted) before round 2 (D-03, D-11).

referee-one:
- D1-1 (low): refuted, pinned (`refute_pinned.py` plant 1: `test_quoted_expansion_keeps_hostile_json_whole` fails).
- D2-1 (low): the run order is a checklist in dependency order (task paths, then FOLD_BASE and the wake arm).
- D5-1 (medium): refuted, pinned: the Step 0 and task-path listings are read by `_super_block` from SKILL.md
  (plant 4: two tests fail).
- D6-1 (low): fold-step runs the block in the controller's checkout, never a subagent in another one.
- D7-1 (medium): the cap eval's fixture scripts a DONE fix and a moved HEAD tree after rounds 1 and 2.
- D8-1 (high): start-step and fold-step run commit-fold's Push consent check before the first command that
  can push, and ask again when the remote or targets changed.
- D8-2 (high): Step 4 holds subagent-driven-development's Finish (rulings, workspace delete, finishing skill)
  until Step 5 ends.
- D8-3 (medium): config-check: after answer (1), only a second `active` continues; `pending` or `none` stops.
- D8-4 (medium): the scalar loader splits on the first `=` only (all ten copies; new round-trip test).
- D8-5 (high): a background dispatch killed without `.exit` is an interrupted dispatch: relay, real_error
  stop, no wait or switch; the host job must outlive the runner's 1800 s.
- D8-6 (high): the pinned lane's refusal follows the runner's effective cap (4 hours at most), no guessed time.
- D8-7 (medium): the code-review fix prompt uses the Compose template.

native Opus high:
- D1-1 (medium): the session-fallback paragraph drops its rounds 4-5 restatement (the table holds it); the
  pinned NO_LADDER sentence stays (plant 5: `test_session_model_mode_skips_resolution` fails).
- D2-1 (low), D8-1 (medium): the run-order checklist above, each step with its proof.
- D3-1 (low): the trust-local NEVER item gives its reason.
- D5-1 (medium): refuted, pinned: the native audit line and the gates sentence must stay in SKILL.md (plant 3).
- D5-2 (medium): SKILL.md names the load set per dispatch outcome (state-management.md's pinned write,
  quota-wake.md).
- D6-1 (medium): Compose gives an exact `$PROMPT_FILE` template.
- D7-1 (low): the external-cli eval names its world (plan, config, injection, a DONE stdout with a BLOCKED
  report).
- D8-2 (medium): the upstream quotes name the installed superpowers 7.0.2 file and the check date.

Refutation runs: `bash tmp/judge-44.2/superpowers/py_scratch.sh tmp/judge-44.2/superpowers/refute_pinned.py`
(plants 1 to 5, each with failures; tmp/judge-44.2/refutations-ai-kit-spec-execute-superpowers.md).
