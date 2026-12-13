---
phase: 49-host-hooks-dispatcher-and-session-hooks
verified: 2026-12-13
status: gaps_found
requirements: [HOOK-02, HOOK-03, HOOK-07]
---

# Phase 49 goal-backward verification

**Historical checkpoint: gaps found.** The original assessment below compares the amended roadmap and requirements with source at `4e5ff04` and a then-changing metrics candidate. Its outstanding claims and next steps are historical; see the integrated evidence update for subsequent Pi integration and remaining limits. No tests, host calls or gates were run for this report.

## Requirements and observable outcomes

- **Dispatcher and layered switches (HOOK-02; criteria 1–2): partial.** `tools/setup.py` at `4e5ff04` contains the registry and wiring functions; `tools/hooks/dispatcher.py` reports launch mode, reads enablement at dispatch and contains advisory, stop, failed-check and opt-in agentless paths. Source and fixture coverage do not establish one effective dispatcher or delivery on every host. Claude's registry still contains separate adapter entries. The roadmap's failed-check, stop and folding advisories must be verified where installed, without blocking.
- **Actual Claude setup versus synthetic delivery:** Following a headless reinstall, the installed Claude advisor matcher was verified to include `Edit` and `Write` as well as its earlier tool names; unrelated settings and earlier unrelated hooks were compared intact. The installer also reported wiring `PostToolUseFailure`, `Stop` and `SubagentStop`. This establishes configuration wiring, not host event delivery. Synthetic edit, search and nested-shell examples and four dispatcher inputs—failed Ruff, `Stop`, `SubagentStop` and interrupted failure—exercise the relevant paths; they are not live deliveries. `claude_event` in `tools/hooks/dispatcher.py` maps non-interrupted recognized failed checks and stop events, while interrupted failures produce no failed-check advice. Verify these behaviors in an actual suitable Claude session and verify other hosts separately.
- **Session advice and metrics (HOOK-03; criterion 3): partial.** Historical tests cover session and install-relative behavior; recheck installed-tool filtering, worktree/checkout advice and model-context plus user-line paths in a scratch installation on the final candidate. At `4e5ff04`, the dispatcher prints numeric metrics supplied to it but that alone does not record both metrics across hosts. In a supplied offline Pi 1.9.0 RPC synthetic session, an actual compaction on the metrics development candidate produced a custom session entry with context window `8192` and inferred hook elapsed time. This is real Pi compaction within a synthetic session, not a measured model compaction duration or cross-host proof. The candidate's `tools/hooks/pi/ai-kit-precompact.ts` records elapsed time around the hook lifecycle and `tools/hooks/dispatcher.py` validates the numbers; elapsed is explicitly inferred. Its changes were still in development when inspected. Establish equivalent supported measurements or honest omissions for the remaining hosts and verify the final integrated candidate.
- **Complex-command guard (HOOK-07; criterion 4): gap.** The phase record reports fixture-checked Claude and Cursor decision encodings, but installed guard paths were advisory only; the selected deny/ask behavior is not demonstrated live. Test every required shape and passing control, configurable thresholds, layered on/off without host-config rewrites, actionable denial guidance and status fallback. The default's least-stopping choice relies on the incomplete host comparison in Phase 48, not measured totals. Do not describe documented or fixture-only decisions as live-enforced.

## Historical evidence retained

The original `49-VERIFICATION.md` reports a focused final runner of 20/20 modules and 1,040 tests, including 26 TypeScript shim e2e tests, 120 architecture tests and 134 wizard tests with 14 scratch-HOME PTY runs. It reports fixes to earlier copied-probe, wake and Pi timeout/reminder failures and coverage for personal opt-in, project preselection, malformed settings, escaping directory symlinks and status wording. Ruff, Pyright and Pylint passed on the changed Python files. Those results belong to that earlier candidate, not necessarily `4e5ff04` or the metrics candidate. The earlier report correctly limited failed-check and stop behavior to synthetic checks and identified full `make test`, release gates and owner checks as pending; subsequent installer wiring narrows only the wiring gap, not the delivery gap.

## Next steps

1. Integrate and freeze the metrics candidate, then verify its Pi result and the applicable session, lifecycle and guard contracts against that exact revision; run the required full project and release gates.
2. Exercise Claude failed-check and stop deliveries safely in a real session, including the interrupted control, and establish applicable other-host delivery and launch-mode evidence. Preserve unrelated configuration and verify opt-in agentless execution boundaries.
3. Complete the Phase 48 guard comparison, then implement or verify each supported action, fallback, status and guidance on the relevant hosts. Check both positive and passing command shapes and byte-preserving toggles.
4. Record host-specific compaction window and duration evidence, label inferred values and leave unavailable values unclaimed. A personal verified cap is not an enterprise or API window; network or VPN recovery requires owner opt-in.

## Integrated evidence update

The Pi metrics change was merged at `6fd8a9d`; the recorded commit gate passed 258/258 modules. A final-shape live offline RPC session with Pi 1.9.0 performed compaction with a synthetic 8192-token window and recorded `inferred_hook_elapsed_ms` of `460.512073`. This is inferred hook lifecycle elapsed time, not measured model compaction duration; the synthetic window is not a verified provider limit. The commit contains the Pi shim, dispatcher validation, documentation and regression coverage.

This narrows the Pi integration and measurement gap, but does not establish cross-host compaction metrics, Claude or other-host event delivery, or live enforcement of the complex-command guard. The remaining host-specific checks and caveats above still apply; current release-gate and prerequisite status require separate verification. No tests or host calls were run for this update.
