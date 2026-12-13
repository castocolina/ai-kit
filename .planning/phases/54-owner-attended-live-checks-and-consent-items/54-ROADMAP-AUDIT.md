# v2.0 roadmap audit and owner handoff

2026-12-13. Phase 54-01 remains partial; the roadmap marks 44.1 complete and 44.2–54 open. The integrated candidate is `c47ed5e114704b0b981a78e27c56fd8bde5047a6` (subject: “Ship reproducible skill copies, safe host synchronization and project Cursor agents”). The aggregate test run passed, but dogfood and owner-attended release gates remain open; phase summaries describe earlier, separately scoped evidence.

## Claude recovery in Phase 44.2

The earlier work identified actionable review and behavior issues. Three of the eleven skills recorded A and eight recorded B. D-14 accepted the eight B grades for this phase and stopped further 44.2 judge loops. D-10 authorized the fourth goal-prompt round. Recovery confirmed a repository test pass at `bc22c9d`, three passing dogfood no-write checks, a scratch installer preview and eleven Claude skill links. Clean-room e2e passed after subsequent isolation and timing fixes. These results span commits.

The previous Claude transcript, as reported by the native agent that read it, records these historical timings and causes; they are not current measurements:

- **Phase 39.1:** The request at 01:56:43 UTC reached planning at 02:12:40, a 15m57s interval. Unit initialization took 2m09s, from 02:00:43 to 02:02:52. The rest included runner and lane checks, stack inspection, wake, recreating prior materials and reading inputs (transcript lines 3797, 4224, 4257, 4607).
- **Phase 39.2:** Duplicate push checks took about four minutes before the actual hooks. On November 25, a replay stopped for memory pressure, followed by 2h23m waiting for direction (lines 21016–21052, 22736–22881).
- **Phases 42 and 43:** Recurring STATE conflicts, gates and restacking took about 4.5 minutes in each phase (lines 38976–39086, 45392–45553).
- **Phase 44.2:** All three eval runners returned HTTP 429, followed by a weekly limit notice (lines 73147, 73162, 73184, 73205).

These observations do not establish that all waiting was avoidable. The recovery record also documents mixed-commit evidence, failed assertions, an incomplete run, and clean-room isolation and timing fixes. Reuse passing checks where their candidate and scope match, but do not treat them as a final integrated pass.

The closing report was still missing a complete run of the selected evals on one candidate. The strict gate failed with eleven stale digests and the generic goal-prompt round cap. The committed fix records and the D-10 exception still need reconciliation. Recovery found four failed assertions and one incomplete run among 27 previously missing worlds, a spec-config trigger false positive, and weak bare-75 and partial-resume results. Fresh native Cursor roster writing, real curated apply, host-off parity, ignored-preview protection and the owner-attended low-confidence listing, order and selection remain unverified. The earlier Claude Code live check belongs to 44.1. See [44.2 Plan 12 summary](../44.2-worked-skills-reach-grade-a/44.2-12-SUMMARY.md).

## Phase status and remaining work

| Phase | Evidence and next check |
| --- | --- |
| 44.1 | Roadmap complete. Low-confidence host-advisor routing includes the earlier Claude Code live check. Carry the open grade work in 999.59. |
| 44.2 | Plan 12 open. Reconcile strict-gate exceptions, run the amended selected coverage on one final candidate and record the outstanding live behavior. |
| 44.3 | Startup landed with a single verified-parent worktree and on-demand indexing. Commit checks covered 87 modules. Fold scored A 92.0; its three high findings were fixed without a new judge round ([fixes](../../judge/verdicts/44.3/ai-kit-commit-fold/r1/fixes.md)). Shipped and installed capability executables matched at verification, while the installed manifest and planner text were still 0.3.1 versus shipped 0.3.2. Refresh awaits disclosed consent and formal integration. |
| 44.4 | Advisor and optional classifier migrated with compatible legacy scripts. Advisor scored A 92.8 with two highs fixed; classifier scored B 88.0 with three highs fixed ([advisor](../../judge/verdicts/44.4/decisions-advisor/r1/fixes.md), [classifier](../../judge/verdicts/44.4/decisions-classifier/r1/fixes.md)). Phase-local full tests, dogfood, scratch preview and additive Claude/pi installation are recorded. TypeSafe was selected by probe. Live classification and an endpoint grant remain open, along with formal closure. |
| 45 | Rules and fold consolidation is in the candidate. Round 1 scored C 78.4 and its seven highs were corrected; round 2 scored B 87.2 and its three highs were fixed. The recorded scoped run passed 123 tests ([summary](../45-project-rules/45-01-SUMMARY.md)). Verify the aggregate audit, delegation and host instruction discovery. Delegated mode records assignments, and the only verified additive project-config route is opencode at fixture level. |
| 45.1 | Generated AGENTS block and linked runbooks exist. Intermediate focused checks passed. Verify repeat preview, integrated behavior and the skill gate. |
| 46 | Area proposals and fixture checks exist. Help behavior was corrected. Verify hook taxonomy, AST checker detection, trusted GSD conditions and the real container/backend path; the pre-fix self-audit retained findings. |
| 47 | Development playbooks and a common delegation header exist. Verify end-to-end delegation and the shared quota interface against the personal verified cap. The intermediate run passed 38/41 modules before later fixes. |
| 47.1 | Lifecycle procedures, close evidence, relocation and outgoing-content checks exist. The new-branch historical-content regression is present in `tests/test_project_rules_playbooks_lifecycle.py`; the later `tmp/all2.log` records that module passing. The combined project-rules skill scored A 92.0 and its three highs were fixed ([fixes](../../judge/verdicts/47.1/ai-kit-project-rules/r1/fixes.md)). Exercise intended push routes and independent bypass checks. |
| 47.2 | Goal pointer, saved full instructions, learned-source provenance and fallback passed 18 focused modules on the phase candidate. Round 3 scored A 92.0; two highs and two mediums were fixed, then all 16 goal-prompt modules passed ([fixes](../../judge/verdicts/47.2/ai-kit-spec-goal-prompt/r3/fixes.md)). The integrated aggregate suite passed on the candidate recorded above. |
| 48 | Hook status and event facts have focused installer, registry, Cursor and wake evidence. Run the owner host checks in the spike and observe actual hook firing. |
| 49 | Layered dispatcher and session hooks passed 20 focused modules including scratch PTY runs. Failed-check and stop delivery remain synthetic. Verify installed host behavior and the release gates. |
| 50 | Synthetic CLI, wake-grid and capture proof is recorded. Verify WAKE-03 with Phase 47 and capture the next real Claude limit and resume. |
| 51 | Notice and macOS paths have synthetic evidence. Session-wake scored A 92.0 and its two highs were fixed ([fixes](../../judge/verdicts/51/ai-kit-session-wake/r1/fixes.md)); that record notes no fix commit was made. Verify a real notifier, reboot with linger and real macOS launchd or the clear refusal. |
| 52 | The candidate contains the 17-skill manifest, builder, shared primitives and generated distribution. Focused dist and architecture results are recorded. Run final drift and ownership checks, settle the scratchpad preservation conflict, and establish public discovery and literal shorthand behavior. |
| 53 | Distribution sync, README and local marketplace are present. The pinned skills CLI and Claude marketplace ran locally in synthetic homes. Verify final drift, the published ref/transport and the host matrix including Pi/Codex separation. |
| 54 | Focused selector coverage passed 628 tests. Current Cursor model and billing, live workflows and owner consent are open. The roadmap depends on 53 and 51. See the next section and [Phase 54 verification](54-VERIFICATION.md). |

The later judge records above use one native Codex `gpt-6.2-sol` medium lane per skill; a second judge was unavailable ([judge report](../../judge/REJUDGE.md)). The post-judgment fixes do not change the recorded scores or establish a fresh verdict; the fix records note their digests are stale by design.

## Observed test time and reuse

On the integrated candidate, `make -k test` exited 0 (`tmp/all2.log`): 251 unit, 3 unit-uv, 9 integration, 30 e2e and 3 architecture modules, plus 57 shell installer tests. The curated-config matrix took 169.8 seconds. Pyright, Vulture and dist-check passed. A synthetic Claude markdown-to-pdf dry run left its temporary HOME empty; health warnings were resolved. `make check-dogfood` (`tmp/dogfood5.log`) passed 3/3 no-write checks but failed because this checkout lacks the `ai-kit-commit-fold` capability. This is not an aggregate release pass.

Historical evidence, not a substitute for the candidate checks: the staged-test hook fell back to the full unit and architecture groups when `.pre-commit-config.yaml` was staged as shared machinery. Logs `tmp/commit-472b.log`, `tmp/resume49.log` and `tmp/resume51.log` report 243, 256 and 261 modules passed respectively. `tmp/all.log` reports the curated-config matrix passing in 173.1 seconds; that is a test duration, not evidence of a Claude delay.

## Backlog

Open entries in the current roadmap, grouped for triage.

- **Host capability and discovery** — 999.6 Codex interactive TUI, 999.20 Claude extra usage, 999.22 headless agent linking, 999.24 document graph overlap, 999.25 free-tier lanes, 999.36 per-host resume labels. Keep the spikes scoped to verified host behavior.
- **Trust, push and test boundaries** — 999.26–999.34 trust digest, probe consent/preview, fold checkpoint behavior, push diagnostics and resync, glob coverage and lower-unit publication; 999.52 real jev client isolation, 999.60 approved dry-run binding, 999.61 per-task transport records, 999.64 reference-aware test pins. Prioritize consent and mutation boundaries when touching the affected flows.
- **Curated-config consolidation** — 999.37–999.47 migrate eleven legacy subcommands; 999.50 align the empty-range receipt and 999.53 centralize root-config resolution. Keep compatibility and apply behavior pinned during migration.
- **Judge, eval and caller contracts** — 999.35 spec-config A; 999.58 advisor-list visibility; 999.59 Phase 42 and 44.1 skills to A; 999.62 cross-AI A; 999.63 spec-review A; 999.65 fixer/checklist contracts; 999.66 framework precedence; 999.67 duplicate fixtures.
- Preserve the roadmap's historical absorbed and done entries. The old 999.3 architecture scope is tracked as ARCH-01 in Phase 52, and the Playwright row from 999.1 is a carried live item. Phase 54's selector is a follow-through on absorbed 999.7. Phase 53 carries the distribution scope from absorbed 999.14. Phase 54 keeps the live part of absorbed 999.8.

## Next actions

1. Resolve the missing `ai-kit-commit-fold` capability and rerun dogfood; reconcile Phase 44.2's strict-gate exceptions and complete applicable single-candidate judge/eval coverage. Keep incomplete checks open.
2. Disclose the stale GSD manifest and obtain owner consent before refresh or any real installation; obtain the scratchpad decision. The synthetic Claude dry run above is not an installed-host or hooks rehearsal. Verify hooks, published distribution and live host discovery on the intended ref. Defer phase closures until their evidence and decisions are complete.
3. Run the FEAT-03 herdr scratch-home matrix and current Cursor project subagent/dashboard verification. At the next real Claude limit, record the payload, output channel and resume; record reboot survival, PreCompact, opencode hooks and Playwright MCP/flatpak evidence. The post-login Cursor status line was already checked in Phase 30.2. Pi steering is optional.
4. Obtain separate owner decisions for the four global marker writes, the TypeSafe key/live image-and-box spike and Laya support recheck, v1.3 housekeeping and each June archive idea. Record dated observations and preserve open roadmap and state entries until their evidence and decisions exist.
