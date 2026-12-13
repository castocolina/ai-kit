# Round 1 fixes

Fix commit: pending — commit this record together with the fixes; no commit was created under the requested no-commit constraint. The judged skill digest is stale by design until its next loop.

- **D8-1 (high):** Corrected reconnect guidance and eval: an existing exact-session hourly arm and a watch started before the down-to-up edge are required; the edge requests guarded fire, not arm. Evidence: `ai_kit_session_wake/cli.py:176-199`, `network_recovery.py:58-74,101-109`, and `fire.py` timing/liveness/lock checks.
- **D8-2 (high):** Distinguished explicit off-by-default hook registration from separate owner consent controls in the skill, reference and eval. Evidence: `tools/setup.py:2002-2005` and `tools/hooks/claude_wake_capture.py:190-210`; the default evidence adapter remains unknown.
- **D5-1 (medium):** Added branch-specific reference loading for reconnect, capture and wake-cap questions; routine operations do not load the cap reference.
- **D7-1 (medium):** Added an exact owner-supplied session arm and ownership-sensitive cleanup eval.
- **D8-3 (medium):** Distinguished the generated Claude argument from installed CLI compatibility and instructed checking `claude --help` before reliance. Evidence: `ai_kit_session_wake/hosts.py:45`; no live CLI probe was performed.
- **D8-4 (medium):** Documented post-arm quota scheduling failure separately from the armed generic timer. Evidence: `ai_kit_session_wake/arm.py:755-763` and `tests/test_wake_cli_integration.py:157`.

Verification: the focused `tests.test_ai_kit_session_wake` regression failed before the documentation fixes and passed afterwards (57 tests). `python3 -m json.tool skills/ai-kit-session-wake/evals/evals.json` and `git diff --check` passed. Eval prompts were updated but not run against a model, as requested.
