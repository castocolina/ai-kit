# Judge round 1 fixes

- D8-1: Stop calibration on a disabled probe, report `settings.problem`, require invalid configuration to be corrected first and explicit owner authorization for a temporary enable; retain the metrics and scratch-file checks.
- D3-1: Explain that removing a session gate leaves prior recorded consent in force and that revocation requires authorization.
- D5-1: Name the screen and ladder reference sections and point conflicting confident local answers to the second-opinion guidance.
- D7-1: Give the one-off eval an observable property and require one screen call; retain scripted ladder coverage.
- D7-2: Separate insufficient evidence from ordered score levels and add a per-rung script trigger.
- D8-2: Ask about the observed frame rather than inferring blame, with an insufficient-evidence option.
- D1-1: Keep general evidence guidance in the reference and retain separate risk, reversibility and ambiguity judgments in the skill.
- Added a calibration documentation regression in `tests/test_decisions_classifier.py`.
- The round's skill digest is stale by design until its next judge loop.
- Fix commit subject: `Respect disabled classification and verify wake recovery prerequisites`.
- No commit or tests were run in this requested pass.
