# v2.0 roadmap audit and owner handoff

2026-12-13. Phase 54-01 remains partial; the roadmap marks 44.1 complete and 44.2–54 open. The integrated candidate is `55231a387d5e740239f97e4903c034e68852a1e3`. The current candidate has a verified **CLEAN-ROOM PASS** for the automated gate; the earlier aggregate pass at `c47ed5e114704b0b981a78e27c56fd8bde5047a6` is separate. Dogfood, the strict gate and owner-attended checks remain open; this is not an overall release pass.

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
| 44.2 | Plan 12 open. [Judge reconciliation](../44.2-worked-skills-reach-grade-a/44.2-JUDGE-RECONCILIATION.md) records historical strict failures at `d7337d5`, not a pass. Reconcile exceptions, run selected coverage on one final candidate and record outstanding live behavior. |
| 44.3 | Startup landed with a single verified-parent worktree and on-demand indexing. Commit checks covered 87 modules. Fold scored A 92.0; its three high findings were fixed without a new judge round ([fixes](../../judge/verdicts/44.3/ai-kit-commit-fold/r1/fixes.md)). Shipped and installed capability executables matched at verification, while the installed manifest and planner text were still 0.3.1 versus shipped 0.3.2. Refresh awaits disclosed consent and formal integration. |
| 44.4 | Advisor r2 scored A 95.2; one high, two medium and two low findings were fixed at `f5359c8` ([fixes](../../judge/verdicts/44.4/decisions-advisor/r2/fixes.md)); the grade check succeeds, but the digest is stale after fixes. The [behavioral eval](../44.4-decisions/44.4-ADVISOR-EVAL.md) includes a partial replay where the approved route remains insufficient, not a full or live pass. Installed links still point to the earlier primary version. Classifier scored B 88.0 with three highs fixed; live classification, endpoint grant and formal closure remain open. |
| 45 | Rules and fold consolidation includes safe Makefile fragment handling. The [integration record](../45-project-rules/45-INTEGRATION.md) reports zero parity findings after the advisory policy update and 165 architecture tests across 3 modules. The static runner `no_parse_call` advisory remains; eight hooks need taxonomy research, GSD checks remain unverified, and live delegation and host discovery remain open. Delegated mode records assignments, not worker writes. |
| 45.1 | Generated AGENTS block and linked runbooks exist. Intermediate focused checks passed. Verify repeat preview, integrated behavior and the skill gate. |
| 46 | Area proposals and fixture checks exist. Help behavior was corrected. Verify hook taxonomy, AST checker detection, trusted GSD conditions and the real container/backend path; the pre-fix self-audit retained findings. |
| 47 | Development playbooks and a common delegation header exist. Verify end-to-end delegation and the shared quota interface against the personal verified cap. The intermediate run passed 38/41 modules before later fixes. |
| 47.1 | Lifecycle procedures, close evidence, relocation and outgoing-content checks exist. The new-branch historical-content regression is present in `tests/test_project_rules_playbooks_lifecycle.py`; the later `tmp/all2.log` records that module passing. The combined project-rules skill scored A 92.0 and its three highs were fixed ([fixes](../../judge/verdicts/47.1/ai-kit-project-rules/r1/fixes.md)). Exercise intended push routes and independent bypass checks. |
| 47.2 | Goal pointer, saved full instructions, learned-source provenance and fallback passed 18 focused modules on the phase candidate. Round 3 scored A 92.0; two highs and two mediums were fixed, then all 16 goal-prompt modules passed ([fixes](../../judge/verdicts/47.2/ai-kit-spec-goal-prompt/r3/fixes.md)). The integrated aggregate passed historically at `c47ed5e` and the current automated gate passed in a clean room at `55231a3`. |
| 48 | Hook status and event facts have focused installer, registry, Cursor and wake evidence. Run the owner host checks in the spike and observe actual hook firing. |
| 49 | Layered dispatcher and session hooks passed 20 focused modules including scratch PTY runs. Failed-check and stop delivery remain synthetic. Verify installed host behavior and the release gates. |
| 50 | Synthetic CLI, wake-grid and capture proof is recorded. Verify WAKE-03 with Phase 47 and capture the next real Claude limit and resume. |
| 51 | Notice and macOS paths have synthetic evidence. Session-wake scored A 92.0 and its two highs were fixed ([fixes](../../judge/verdicts/51/ai-kit-session-wake/r1/fixes.md)); that record notes no fix commit was made. Verify a real notifier, reboot with linger and real macOS launchd or the clear refusal. |
| 52 | The [inventory](../52-script-ownership-and-dist/52-SCRIPT-INVENTORY.md) lists 357 tracked script paths, not proof of reachability or dead code. The scratchpad is retained; its deletion requirement remains unresolved. Verify final drift, ownership, public discovery and literal shorthand behavior. |
| 53 | The [offline host matrix](../53-install-and-readme/53-HOST-MATRIX.md) records the fresh selected Pi root fix: RPC found all eight eligible skills and zero for an empty eligible selection. When Pi is unselected it can still discover shared skills. Claude, OpenCode and Cursor runtime discovery, published transport and owner rollout remain open. |
| 54 | Focused selector coverage passed 628 tests. Current Cursor model and billing, live workflows and owner consent are open. The roadmap depends on 53 and 51. See the next section and [Phase 54 verification](54-VERIFICATION.md). |

The later judge records above use one native Codex `gpt-6.2-sol` medium lane per skill; a second judge was unavailable ([judge report](../../judge/REJUDGE.md)). The post-judgment fixes do not change the recorded scores or establish a fresh verdict; the fix records note their digests are stale by design.

## Observed test time and reuse

At `55231a3`, the verified **CLEAN-ROOM PASS** (`tmp/clean-release.log`) covers the automated gate: `make e2e-docker` exited 0 on Podman with Python 3.12 and Node 24; `make test` passed 251 + 3 + 9 + 30 + 3 = 296 modules and 57 installer tests, with the curated matrix at 176.3 seconds; `make lint` passed shellcheck and py-compile. The orchestrator verified SHA256 of all 26 changed files in `tools`, `skills`, `tests`, `dist` and `Makefile` against the image using `tmp/files-final.sha` (relative to `d7337d5`). Dogfood, the strict gate and owner checks remain open; this is not an overall release pass.

Historically at `c47ed5e`, `make -k test` exited 0 (`tmp/all2.log`): 251 unit, 3 unit-uv, 9 integration, 30 e2e and 3 architecture modules, plus 57 shell installer tests. The curated-config matrix took 169.8 seconds. Pyright, Vulture and dist-check passed. A synthetic Claude markdown-to-pdf dry run left its temporary HOME empty; health warnings were resolved.

The later `tmp/final-live.log` shows 3/3 no-write guards executed and dogfood failed on the missing `ai-kit-commit-fold` capability; it also prints judge digest and round-cap notices, not a strict judge pass. `tmp/capability-preview.log` aborted: the executable command module has no pinned hash, and a computed SHA-512 would be recorded at install. Explicit owner consent is required before installation. This is not a release pass.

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
2. Disclose the stale GSD manifest and unpinned capability module and obtain explicit owner consent before refresh or installation; retain the scratchpad while its deletion requirement remains unresolved. The synthetic Claude dry run above is not an installed-host or hooks rehearsal. Verify hooks, published distribution and live host discovery on the intended ref. Defer phase closures until their evidence and decisions are complete.
3. Run the FEAT-03 herdr scratch-home matrix and current Cursor project subagent/dashboard verification. At the next real Claude limit, record the payload, output channel and resume; record reboot survival, PreCompact, opencode hooks and Playwright MCP/flatpak evidence. The post-login Cursor status line was already checked in Phase 30.2. Pi steering is optional.
4. Obtain separate owner decisions for the four global marker writes, the TypeSafe key/live image-and-box spike and Laya support recheck, v1.3 housekeeping and each June archive idea. Record dated observations and preserve open roadmap and state entries until their evidence and decisions exist.
