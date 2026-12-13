---
phase: 53-install-and-readme
verified: 2026-12-13
status: gaps_found
---

# Phase 53: Goal-backward verification

**Scope:** DIST-02, DIST-04, DIST-06, DIST-07 and DIST-08. Requested candidate `4e5ff04` is the parent of actual HEAD `00434c3`. The later commit adds Phase 53 and 54 planning evidence; its Phase 53 host matrix includes the supplied installed-output listing below. Source and tests are unchanged by that commit. No suites, installs or host calls were run in this verification.

## Criteria and evidence

1. **Safe staged sync — partial.** `tools/setup.py` routes setup and wizard sync to `tools/dist_skill_sync.py`, whose planner, ledger, staging and transaction code check owned copies; `tests/test_dist_sync.py` covers the implementation. The `bbcdff2` staged check reports 30 sync tests passed. A prior offline matrix reports 15 host-selection cases, successful apply and byte-unchanged dry runs with cached `skills@1.9.0`; these are isolated synthetic homes, not a real-home rollout or proof of every migration case on the final candidate.
2. **Install documentation — implemented, publication unverified.** `README.md` documents the pinned explicit `dist/skills` tree URL and local Claude marketplace; `.claude-plugin/marketplace.json` supplies the skill list. `53-02-SUMMARY.md` reports a local Claude marketplace fixture with 17 skills plus `ai-kit-judge`. The README uses a published-ref placeholder; production GitHub transport and a published marketplace are not established.
3. **Wizard — evidence incomplete.** The phase summary reports an isolated wizard check, and the staged check reports 15 `tests/test_wizard_pty.py` tests passed under uv. The inspected record does not identify a complete current-candidate interactive skills-card confirmation with a verified stage; obtain its command and observed output or repeat it in an authorized scratch home.
4. **Unique discovery and Pi separation — gap.** `53-HOST-MATRIX.md` documents Pi and Codex runtime discovery and the fix for a fresh Pi directory. It also records that a Codex-only selection leaves Pi discovering shared skills: host selection alone does not enforce Pi isolation. The later installed-output evidence reports Claude and OpenCode each listing the eight installed ai-kit/decisions names exactly once after a five-skill request plus three dependencies. This is a selected subset, not every skill/combination. Cursor discovery remains unverified; the requested machine doctor observation and owner rollout remain outstanding.
5. **Owned skills only — partial.** `AGENTS.md` states the ownership rule; `tests/test_dist_sync.py` covers sync safety. Historical staged tests passed, but no new negative installer test or complete final gate was run here.
6. **Replay and drift — partial.** `tools/dist_skill_sync.py` records selection and compares owned content; `tools/config_doctor_checks.py` supplies distribution diagnostics. Tests and prior matrix support repeat installation, but the inspected evidence does not establish a final-candidate edited-copy drift demonstration for every host.

## Outstanding

Complete the host discovery matrix, including Cursor and the Pi-omitted shared-root case; establish whether the latter meets the intended selection contract. Record the real wizard scratch run, edited-copy per-host drift, final `dist-check` and full gates. Verify public transport and published ref separately, and obtain consent before a real-home install or machine doctor check. Phase 52's unresolved literal shorthand and owner-material conflict remain dependencies, not Phase 53 passes.
