# Round 3 fixes

Fix commit: same commit as this record. The round digest is stale by design until the next judge loop.

- D8-1 (high): Claude `/goal` version-floor evidence is a candidate, not workspace availability. Detect leaves it unverified without reading host config; render retains the unavailable example and selects a surviving fallback. The host reference records the user's verified vendor requirements: workspace trust, effective `disableAllHooks`, and managed `allowManagedHooksOnly`.
- D8-2 (high): detect and render reject unsupported plan paths before basename matching; basenames and top-level `docs/superpowers/plans/<file>` remain accepted. The regression creates different same-named files and checks both entry points and a valid path.
- D7-1 (medium): the gray-area eval names decisions-advisor and independent judgment. Its rendered output is checked with synthetic usable and unusable classifier states.
- D8-3 (medium): the synthetic `/gsd-autonomous` row uses `session list` as its source; the reference and CLI test match.

Evidence: before the fix, the focused CLI and host modules failed on both unsupported paths being accepted and the version being labelled available. After the fix, `python3 tools/run_unittest_parallel.py` on the 16 `tests.test_ai_kit_spec_goal_prompt_*` modules passed 16/16, including the golden and e2e modules, with `UV_PROJECT_ENVIRONMENT=$(realpath ../../../.venv)` and `UV_NO_SYNC=1`. No live availability probe, configuration read, or judge run was performed.
