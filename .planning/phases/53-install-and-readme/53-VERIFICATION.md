---
phase: 53-install-and-readme
verified: 2026-12-14
status: gaps_found
---

# Phase 53: Goal-backward verification

**Scope** covers DIST-02, DIST-04, DIST-06, DIST-07 and DIST-08. The December 14 verification covers published commit `cd6168a2ce427d1952ad5878df03a66a17aac491`. The December 13 review inspected planning commit `00434c3`, whose parent `4e5ff04` was the requested code candidate. The historical review drew on the supplied host matrix and ran no suites, installs or host calls of its own.

## Historical criteria and evidence

1. **Safe staged sync — partial.** `tools/setup.py` routes setup and wizard sync to `tools/dist_skill_sync.py`, whose planner, ledger, staging and transaction code check owned copies; `tests/test_dist_sync.py` covers the implementation. The `bbcdff2` staged check reports 30 sync tests passed. A prior offline matrix reports 15 host-selection cases, successful apply and byte-unchanged dry runs with cached `skills@1.9.0`; these are isolated synthetic homes, not a real-home rollout or proof of every migration case on the final candidate.
2. **Install documentation — current evidence below.** The earlier `53-02-SUMMARY.md` reports a local marketplace fixture with 17 skills plus `ai-kit-judge`. The public-commit probe below supersedes the earlier publication gap for that commit.
3. **Wizard — evidence incomplete.** The phase summary reports an isolated wizard check, and the staged check reports 15 `tests/test_wizard_pty.py` tests passed under uv. The inspected record does not identify a complete current-candidate interactive skills-card confirmation with a verified stage; obtain its command and observed output or repeat it in an authorized scratch home.
4. **Unique discovery and Pi separation — gap.** `53-HOST-MATRIX.md` documents Pi and Codex runtime discovery and the fix for a fresh Pi directory. It also records that a Codex-only selection leaves Pi discovering shared skills: host selection alone does not enforce Pi isolation. The later installed-output evidence reports Claude and OpenCode each listing the eight installed ai-kit/decisions names exactly once after a five-skill request plus three dependencies. This is a selected subset, not every skill/combination. Cursor discovery remains unverified; the requested machine doctor observation and owner rollout remain outstanding.
5. **Owned skills only — partial.** `AGENTS.md` states the ownership rule; `tests/test_dist_sync.py` covers sync safety. Historical staged tests passed, but no new negative installer test or complete final gate was run here.
6. **Replay and drift — partial.** `tools/dist_skill_sync.py` records selection and compares owned content; `tools/config_doctor_checks.py` supplies distribution diagnostics. Tests and prior matrix support repeat installation, but the inspected evidence does not establish a final-candidate edited-copy drift demonstration for every host.

## Public commit evidence — 2026-12-14

The public bootstrap clone, immutable skills tree and Claude marketplace clone reached the same published commit. The skills CLI used a preprovisioned package, so npm registry download remains untested. All 16 direct-copy trees matched committed dist bytes and modes. Marketplace details listed 16 skills and one agent. Bare `castocolina/ai-kit` instead copied 25 eval files for the executor, leaving the literal DIST-01 criterion unmet. [Host matrix and commands](53-HOST-MATRIX.md)

The fresh and existing bootstrap dry runs left the scratch home unchanged. Apply and bare replay passed. `make dist-check` passed inside the published clone. The drift reader reported edited owned copies at all three physical roots. Replay exited 1 and preserved the edits. A fresh install with a foreign same-name executor exited 1 and preserved its checksum.

Installed-output listings showed seven expected skills exactly once on Claude, OpenCode and Codex, including one executor and one project-rules entry. Pi listed six eligible skills when selected. With Pi omitted, it still discovered all seven shared skills. Cursor initialized locally and then required authentication before a runtime listing. The successful listings contained no retired entries.

## Outstanding

Cursor runtime discovery needs an authorized authenticated check. The Pi-omitted discovery contract and the Phase 52 literal shorthand and owner-material blockers remain open. Complete remaining wizard acceptance evidence, full gates, and the owner-attended rollout and machine doctor observation. Obtain consent before real-home changes.
