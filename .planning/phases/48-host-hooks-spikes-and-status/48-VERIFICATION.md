---
phase: 48-host-hooks-spikes-and-status
verified: 2026-12-13
status: gaps_found
requirements: [HOOK-01, HOOK-04, HOOK-05, HOOK-06]
---

# Phase 48 goal-backward verification

**Result: gaps found.** The status and Cursor path work has focused historical evidence, but the roadmap's host-spike and guard-comparison criteria are not complete. This is a read-only re-verification against the amended roadmap and requirements, source at `4e5ff04`, the phase records and supplied observations. No tests, host calls or full gates were run for this report.

## Requirements and observable outcomes

- **Hook status (HOOK-01; criterion 2): partial.** `tools/setup.py` at `4e5ff04` defines `HOOK_REGISTRY`, selects rows with `hook_rows`, and implements status reporting. The historical verification reports focused registry and setup tests, including read-only installer wiring status. The status describes configured wiring and settings, not host trust or actual event delivery; a current complete machine-wide status observation and final-candidate gate are not established here.
- **Cursor path split (HOOK-04; criterion 3): supported with a runtime boundary.** The historical focused run includes a scratch-home split test and Cursor agents tests. `48-SPIKE.md` records static inspection of installed Cursor CLI 2026.11.13-eacade1: user hooks resolve under the home directory while CLI config has separate override precedence. It also cites current documentation on legacy project-only subagent links. Static inspection and scratch tests do not establish Cursor desktop behavior or live firing.
- **Host facts (HOOK-05; criterion 1): incomplete.** `48-SPIKE.md` distinguishes verified, documented-only and pending observations for Claude reset fields, Pi, OpenCode, Codex, Copilot and background wake. Its offline Pi 1.9.0 RPC startup callback verifies a marker only, not a delivered briefing. A later supplied offline synthetic Pi session observed real compaction and an entry on a development candidate, not live briefing delivery or proof for another host. Actual trust, child delivery, Copilot hook firing, natural personal-limit reset text and a second background wake remain open as specified in the spike.
- **Guard comparison (HOOK-06; criterion 4): incomplete.** The spike records documented host mechanics and conditional per-call wait/rejection counts, not measured stopped-flow totals. Same-directory and project `cd`, chains, pipes, heredocs, redirects, subshells, removal, untraceable commands and auto-mode behavior remain to be measured per host. Claude's `ask` under `bypassPermissions`, matching permissions rules and equivalent host mechanisms remain subject to the listed checks. Documentation or synthetic inputs must not be promoted to observed host behavior.

## Historical evidence retained

The prior `48-VERIFICATION.md` reports 608 tests across five modules: registry 23, registry e2e 20, setup 483, tool substitution 72 and Cursor agents 10. It separately reports 75 wake tests (8 hook, 22 reset and 45 fire). Ruff and Pyright were clean on the four specified changed Python files and Pylint on `tools/setup.py`. These are supplied historical results, not a current full-suite run or proof of hook firing. `48-SPIKE.md` preserves installed versions, sources, observations and the exact outstanding owner checks.

## Next steps

Complete the harmless scratch and owner-attended spike matrix in `48-SPIKE.md`, recording versions, permission mode, results and measured stops separately from documentation; verify live behavior only where consent and an appropriate interactive session exist. Capture a natural personal limit without deliberate exhaustion, and opt in before network or VPN recovery. Recheck status and Cursor behavior on the final candidate, then run the required phase and project gates. Do not infer enterprise or API windows from a personal cap.
