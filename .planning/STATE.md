---
gsd_state_version: "1.0"
milestone: v2.0
milestone_name: Skill Refactor
current_phase: 54
current_phase_name: Owner-attended live checks and consent items
status: in_progress
stopped_at: "Recovery integrated; verification gaps remain open"
last_updated: "2026-12-14"
last_activity: 2026-12-14
last_activity_desc: Refreshed tested candidate and outstanding recovery work
state_head: fba58c3
progress:
  total_phases: 45
  completed_phases: 29
  tracked_plans: 387
  plans_with_summaries: 387
  percent: 64
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-11-02)

**Core value:** ai-kit must never corrupt uz's AI-CLI configuration and must never claim more certainty than it has
**Current focus:** Integration of phases 45–54 and outstanding verification

## Current Position

As of 2026-12-14, tested code candidate `fba58c3` (tree `1e60dfe4048512355571ae05c8176cb47c98369d`) is in progress; earlier candidates `4c6a67b`, `0cc1716`, `2a4b9ed` and `049a58d` are historical, and the recovery worktrees and their lanes have been integrated. Rollback checkpoint `checkpoint/v2-recovery-93ca6c9` remains. The earlier milestone audit at `93ca6c9` is historical evidence against release candidate `1242ec5`; the updated [milestone audit](v2.0-MILESTONE-AUDIT.md) is not a completion verdict. Continue from the [recovery goal](goals/2026-12-13-v2-recovery.md), checking evidence against the integrated candidate. Owner and platform checks remain open.

The historical snapshot at `2a4b9ed` recorded 29 of 45 roadmap phases and 127 of 196 requirements checked, 30 specs and 29 stale native verification reports. For refreshed native counts, consult [v2.0 statistics](v2.0-STATS.md) and check its generation and candidate before treating any count as current. All 387 indexed plans have summaries, including partial work; summaries do not establish closure. Phase 44.1 is the last recorded owner interview; review evidence through phase 54, and take phase 44.2 wave 12 verification as the next dependent closure. Other findings include gaps and human checks. Phase 54 is `gaps_found` with no outstanding implementation plan: see its [verification](phases/54-owner-attended-live-checks-and-consent-items/54-VERIFICATION.md), [roadmap audit](phases/54-owner-attended-live-checks-and-consent-items/54-ROADMAP-AUDIT.md), [archive audit](phases/54-owner-attended-live-checks-and-consent-items/54-ARCHIVES.md), [prior phases](phases/54-owner-attended-live-checks-and-consent-items/54-PRIOR-PHASES.md), and [Herdr experiment](phases/54-owner-attended-live-checks-and-consent-items/54-HERDR.md). The installed commit-fold capability matches 0.3.2. No release or live acceptance is claimed.

Public candidate `1c071f4` is historical. Public installation at `9834e35` was previously verified; the earlier `113ad23` release was verified against GitHub HEAD, a public clone and clean prompt metadata. Later [phase 44.2 replay findings](phases/44.2-worked-skills-reach-grade-a/44.2-REPLAY.md) and [scratch-world evidence](phases/44.2-worked-skills-reach-grade-a/44.2-WORLDS.md) do not close the strict gate, remaining replay or live proofs; synthetic evidence is not live verification. The later routing experiment is bounded, not proof of live activation.

The single executor shipped in `9ac9ee1`. Candidate `dc0102b` clarifies active-run completion, corrects restored lane selection and rejects blank external lane fields. Both workers received explicit Ponytail instructions in a mediated replay at `cd6168a`. The four frozen assertions passed with stand-in workers and reviewers. The local fold preserved the reviewed tree and stopped without push consent. Live delegation, quota wake, unresolved close counts and multi-plan GSD checkpoint behavior remain open. The next dependent closure is phase 44.2 wave 12.

Before the final type correction, the host passed 302 modules, 57 installer checks and lint with AST-equivalent Ruff line wrapping during the run. After an explicit dictionary check for PR responses, Pyright and seven affected modules passed. Clean Podman passed all 302 modules, 57 installer checks and lint on the exact final code tree. Twelve focused modules matched across six environments. The dry run preserved the scratch home. Upgrading both executor skills from `27851d0` left one executor in each Claude and shared root, including on repeat. The previous worktree remains clean. Dogfood passed all three no-write guards and config checksums matched.

Single native judge loops 54.11 and 54.12 graded rules 94.4% and execution 91.2% before corrections. All three high findings and the whitespace issue were fixed. The strict diagnostic still reports 14 stale digests, two retired skills and the historical round cap. Blind routing matched 398/400 labels and a fresh focused retest matched 62/62. See the [milestone audit](v2.0-MILESTONE-AUDIT.md) for evidence and remaining gaps.

Historically, Podman recorded 302 modules and 57 installer checks with lint. The plain run recorded 254 unit, 3 uv, 11 integration, 31 e2e and 57 installer checks; arch initially failed on a synthetic model label, which was fixed, followed by a focused retest and arch 3/3 passing. See `tmp/scope71/{test73,recheck73,podman73,commit73,list-final73}.log`. [Remaining replays](phases/44.2-worked-skills-reach-grade-a/44.2-REMAINING-REPLAYS.md) records 110/110 and 17 earlier attempted, with partial failures; strict judge currentness remains open.

Historically, at the tree `7b33da64833f34839243a4904e0c5719d9bf5864` matching `0cc1716`, `tmp/suc55/finaltest.log` records 300 passing modules (252 unit, 3 unit-uv, 11 integration, 31 e2e and 3 arch) plus 57 installer checks. The earlier `ac88c20` environment matrix recorded 299 modules in each of six matching environments (`tmp/suc55/envmatrix.log`); it is not a matrix pass on the new tree. Judge loops 54.5 and 54.6 used single native Sol medium reviews per skill, not multi-lane reviews; grades and fixes are in [REJUDGE.md](judge/REJUDGE.md). `tmp/suc55/strict59.log` reports 14 stale digests, the retired fold record without a live digest, and the phase 44.2 historical goal round-cap violation; no waiver applies. Historically at `049a58d`, 58 selected modules, an isolated mixed phase 16–17 render, `make lint`, `make check-dogfood`, the scratch installer dry run, install and repeat, and host listings passed. Pi excludes the goal skill by design; Cursor was unavailable. An initial OpenAPI endpoint returned 503; a fresh attempt was clean. Dogfood also passed after W027 was resolved in a historical regression run on preserved `27851d0`, where 269 tests passed. See the [verification summary](quick/261213-sbd-align-classifier-examples-with-safe-shel/261213-sbd-SUMMARY.md), [review summary](quick/261213-skh-keep-verified-phases-out-of-execution-ra/261213-skh-SUMMARY.md), and [scratch-world evidence](phases/44.2-worked-skills-reach-grade-a/44.2-WORLDS.md) for the separate follow-up and its limits.

### Historical candidate evidence

At the earlier handoff, primary checkout `release/v2-project-rules` was at candidate `734d643`. GitHub PRs #17, #18 and #20–#25 merged through phase 44.1 into main `dbcd4db`, the exact tree of `cbec212`. Historical phase 44.2 SHAs remain intact for judge and evidence links; newer changes are grouped by feature. Release preparation continues; no subsequent merge, push or phase closure is claimed. Phase 54-01 remains partial without a summary.

The [quick release summary](quick/261213-nbf-generate-the-commit-fold-adr-through-pro/261213-nbf-SUMMARY.md) records the generated ADR, installer migration, runner fixes and single native reviews (goal 96.0 A, one high; rules 94.4 A, two highs; fixes leave digests stale). Candidate clean-room verification passed: 251 unit, 3 unit-uv, 9 integration, 30 e2e and 3 arch modules, 57 installer shell tests, shellcheck and py-compile; the curated matrix took 182.5 seconds. The supplied SHA manifest matched changed code, tests, distribution, docs and AGENTS bytes here and in the image. Primary `make dist-check` and `make check-dogfood` passed, the latter with 3/3 no-write guards after project-local installation. [Phase 54 verification](phases/54-owner-attended-live-checks-and-consent-items/54-VERIFICATION.md) records partial FEAT-03 checks; strict closure, live tests and formal checkboxes remain open.

The owner authorized autonomous conflict resolution, dependency sequencing, merging tested work into main and pushing origin for this run. Earlier leave-main and no-push instructions in `2026-12-13-v2-0-verification.md` are superseded for this run; that historical file is not the next handoff. This grants no standing authority for future projects or unrelated real account access.

Both worktrees have project-scope `ai-kit-commit-fold` 0.3.2 installed under delegated authorization after disclosure. The reviewed CJS executable differences were the consolidated skill path and unavailable message; live GSD lists it active and `cmp` matches the shipped files. Nine retired links were backed up and migrated to consolidated Claude/Pi links; a synthetic dry run and install verified both. Project rules generate the [commit-fold ADR](../docs/adr/ai-kit-commit-fold.md) and AGENTS link idempotently for confirmed GSD projects; generation does not install the capability.

Historical candidate `1391a0d` integrated work through phases 52–53 and Cursor FEAT-02. Its `make e2e-docker` clean-room run passed (`tmp/accepted.log`): 251 unit, 3 unit-uv, 9 integration, 30 e2e and 3 arch modules (296 total), 57 shell installer tests, plus shellcheck and py-compile; the curated matrix took 214.7 seconds. The supplied `tmp/accepted.sha` matches all changed tracked source, tests, dist, docs and AGENTS files in the container. `make dist-check`, Pyright and Vulture passed, including test-only Git fixture fix `a35bf60`. Passes at `c47ed5e` and `55231a3` are separate.

Historically, `make check-dogfood` (`tmp/actual-dogfood.log`) ran 3/3 no-write guards but failed for the missing capability; `tmp/capability-preview.log` aborted on the unpinned module. After installation, dogfood passed with 3/3 guards in the integrated worktree and subsequently in the primary checkout. The focused judge grade check passed with stale-digest warnings; the strict gate and owner checks remain open. No overall release pass is claimed.

- Phase 44.2: [successor coverage](phases/44.2-worked-skills-reach-grade-a/44.2-SUCCESSOR-COVERAGE.md) statically compares 22 retired cases: 14 assertion lists match by ID, 7 complete objects match after fixture path updates, and 2 IDs are absent. The [remaining replays](phases/44.2-worked-skills-reach-grade-a/44.2-REMAINING-REPLAYS.md) record 110/110 selected cases and 17 earlier attempts, with partial failures; triggers and owner live HV requirements remain unresolved. [Judge reconciliation](phases/44.2-worked-skills-reach-grade-a/44.2-JUDGE-RECONCILIATION.md) records historical strict failures; D-14 accepts recorded B grades, not an A or strict-gate waiver.
- Phase 44.3: `a52bbce` removes synchronous startup brief discovery while retaining local branch guards and hotfix identity; planning and first wave prepare the brief, and the optional initializer is inactive. The commit hook passed 113 modules. A separate focused run passed 660 tests across 11 modules. The earlier 0.3.1 manifest and planner drift is historical; both worktrees now have project-scope 0.3.2 installed after disclosure and delegated authorization. Formal integration remains open.
- Phase 44.4: `5df0671` follows advisor r3's native Sol medium A 94.4 with zero highs; corrections leave its digest stale. The [behavioral eval](phases/44.4-decisions/44.4-ADVISOR-EVAL.md) recorded 16/18 primary cases and 5/5 boundary repetitions; both missed targeted conditions were corrected in three repeats each, not an unconditional or live pass. Classifier's prior B 88 remains unchanged. Historically, primary `cf7437b` passed dogfood and contained two advisor backports; all six installed SKILL and reference links matched the decision instructions, not an integrated installation. Primary `d4192b9` reconciled the installed decision backports without changing the `bd10d22` tree.
- Phase 45: [integration evidence](phases/45-project-rules/45-INTEGRATION.md) records zero parity findings and host-level integration with two separate native proposal workers; the CLI validates assignments and the host launches workers, with no live target mutation. Project rules r2 scored A 92.0; one high was corrected, including unreadable README and path fixes, leaving the [digest stale](judge/verdicts/47.1/ai-kit-project-rules/r2/fixes.md). The architecture `no_parse_call` advisory, eight unclassified hooks and unverified GSD checks remain.
- Phase 47.2: `b40e6d4` / R18 requires a verified personal subscription, matching window and known reset only after a stop, with no periodic preflight. The historical [goal pointer and full goal](goals/2026-12-13-v2-0-verification.md) include seven sanitized handoff rails and a manual fallback; its leave-main and no-push instructions are superseded for this run and it is not the next handoff. Codex slash support is unverified. `6169d30` checks notification availability before composition.
- Phase 52: the [inventory](phases/52-script-ownership-and-dist/52-SCRIPT-INVENTORY.md) lists 357 script paths, not a dead-code verdict. The scratchpad is retained; its deletion requirement remains unresolved.
- Phase 53: the [offline host matrix](phases/53-install-and-readme/53-HOST-MATRIX.md) records the fresh selected Pi root fix and RPC discovery of all eight eligible skills and the empty selection. When Pi is unselected it can still discover shared skills; other host discovery and public transport remain open.

Historical roadmap snapshot: 29 of 45 v2.0 phase checkboxes checked (64% rounded down). All 387 indexed non-backlog plans have matching summaries, including partial work. A summary is not proof of plan or phase closure; see [v2.0 statistics](v2.0-STATS.md) for native counts and their snapshot provenance.

Skill-judge grades and findings remain as recorded in `.planning/judge/REJUDGE.md` and the correction records; corrections do not retroactively change grades or establish fresh verdicts. Owner rollout and remaining live checks are open; the previously required capability refresh is complete. No overall live release is claimed.

## Performance Metrics

**Velocity:**

- Matching plan summaries: 387 of 387 indexed non-backlog plans (artifact count, not a closure verdict)
- Average duration: ~36 min
- Total execution time: ~1h 59min

**By Phase:**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| 1.1 Autonomous-Run Infrastructure | 1 | ~50min | ~50min |
| 1.2 Multi-CLI Runtime Foundation | 4 | - | - |
| 2 Opencode Provider Management | 2 | - | - |
| 3 Tool-Substitution Awareness Hook | 2 | - | - |
| 4 Config Doctor | 3 | - | - |
| 5 Usage Metrics Dashboard | 6 | - | - |
| 6 AGENTS.md Rules Checker Skill | 0 | - | - |
| 7 Curated GSD Config Skill | 0 | - | - |
| 8 Status-line Quota Color Refactor | 0 | - | - |
| 9 AGENTS.md Checker Prune | 0 | - | - |
| 10 Makefile Rules Checker | 0 | - | - |
| 11 Pre-commit Rules Checker | 0 | - | - |
| 12 Architecture Rules Checker | 0 | - | - |
| 13 Docker Rules Checker | 0 | - | - |
| 14 CI/CD Rules Checker | 0 | - | - |
| 15 Rules Orchestrator | 0 | - | - |
| 8.1 | 1 | - | - |
| 15.1 | 5 | - | - |
| 16.1 | 31 | - | - |
| 18.1 | 22 | - | - |
| 29.1 | 6 | - | - |
| 30.1 | 6 | - | - |
| 30.2 | 5 | - | - |
| 32.1 | 9 | - | - |
| 32.2 | 5 | - | - |
| 32.3 | 5 | - | - |
| 32.4 | 9 | - | - |
| 32.5 | 10 | - | - |
| 33 | 12 | - | - |
| 34 | 10 | - | - |
| 38 | 27 | - | - |
| 39 | 19 | - | - |
| 39.1 | 13 | - | - |
| 39.2 | 10 | - | - |
| 40 | 13 | - | - |
| 41 | 14 | - | - |
| 42 | 12 | - | - |
| 43 | 11 | - | - |
| 44 | 11 | - | - |
| 44.1 | 7 | - | - |

**Recent Trend:**

- v1.0–v1.3 are shipped with carried owner items; v2.0 is in progress.
- Phases 45–53 and partial Cursor work were in historical candidate `1391a0d`, whose clean-room automated gate passed. Dogfood later passed in the integrated worktree after capability installation; rerun it before push. The strict gate, owner checks and formal closures remain open.

*Updated after each plan completion*
**Per-Plan Metrics:**

| Plan | Duration | Tasks | Files |
|------|----------|-------|-------|
| *Archived 2026-11-22 (phase 38 close), 2026-11-24 (phase 38.1), 2026-11-25 (phase 39), 2026-11-26 (phases 39.1, 39.2) and 2026-11-27 (phases 40, 41): the per-plan rows are in STATE-ARCHIVE.md* | - | - | - |
| *Phases 42–44.1: see [v2 performance history](milestones/v2-performance-history.md)* | - | - | - |

## Accumulated Context

### Decisions

Decisions are logged in PROJECT.md Key Decisions table.

- v1.0: All 5 ingested proposal PRDs (Phases 1.1-5) shipped 2026-09-09/10; no
  ADR locks any of them — roadmap approval was the acceptance step.
- v1.1: Phase numbering continues from v1.0's last phase (Phase 6 starts
  right after Phase 5) rather than resetting to 1, per `ROADMAP.md`'s Phase
  Numbering convention (2026-09-10).
- v1.1: Phases 6-8 map 1:1 to the 3 pending todos that seeded this
  milestone's scope (AGENTS.md checker, curated config skill, status-line
  color refactor) — no additional phases created, none merged, since each
  already forms a coherent, independently-deliverable unit.
  a fetch-behavior bugfix: --depth 1 already implies --single-branch per
  git-scm.com/docs/git-clone unless --no-single-branch is given.
  after a live user report that Phase 8's `util_rate_burn_ratio` formula
  (`pct / remaining_fraction`) rendered low usage well into a rate-limit
  window as an urgency color (25% used, half the window elapsed, read
  YELLOW/orange). Reverses the formula to `pct / elapsed_fraction` (a pace
  signal) per the user's explicit, live-confirmed direction choice — see
  `08.1-CONTEXT.md` for the full decision and why it reopens Phase 8's own
  "Formula Direction — Resolved" call. Independent of the v1.2 chain; a
  starting diff already exists on branch `fix/8.1-status-line-rate-burn-pace`
  (commit `fc2d8bb`), 302/302 tests passing, not yet merged to main.
- v1.2: Phase numbering continues from v1.1's last phase (Phase 9 starts
  right after Phase 8), per ROADMAP.md's Phase Numbering convention
  (2026-09-13).
- v1.2: Phases 9-15 map 1:1 to this milestone's 7 requirements (one new or
  modified skill each) and form a strict dependency chain — agents-prune ->
  makefile -> precommit -> arch -> docker -> cicd -> all — unlike v1.1's
  mutually-independent Phases 6-8. Each domain checker builds on the
  shared-package conventions and dropped-logic ownership the prior phase
  established, and the orchestrator (Phase 15) needs all 5 domain checkers
  plus the Phase 9-pruned agents checker to exist before it can aggregate
  them.
- v1.2: Phase 12 (`ai-kit-project-rules-arch`) promotes and resolves
  ROADMAP.md's former backlog entry "999.3: Architecture-layer test suite
  (BACKLOG)" at this milestone's scoped-down, form/convention-only ambition
  (arch-test Makefile target existence/chaining/AST-only verification) — NOT
  the backlog note's full dependency-direction/layering-boundary enforcement
  ambition, which stays an explicitly-flagged known gap per the design spec.
  The backlog stub itself is left unchanged in ROADMAP.md (a dated note was
  appended after it pointing to Phase 12); this is its resolution, not a
  duplicate.
- v1.3: Phase numbering continues from v1.2's last phase (Phase 15.2) — v1.3
  starts at Phase 16, per ROADMAP.md's Phase Numbering convention
  (2026-09-23). Roadmap derived from this milestone's 31 requirements
  (SPEC/INV/REC/XAI/SKL/APP/EVAL prefixes — REQUIREMENTS.md's earlier "29
  total" placeholder was a stale pre-roadmap estimate, corrected to the
  actual count during roadmap creation) into 7 phases (16-22), following the
  source spec's §10 delivery-phase split. Phase 17 (originally one
  "curated-config rewrite" phase per the spec) was split into Phase 17
  (inventory + recommend) and Phase 18 (cross-AI + skills + apply) because
  the combined scope (18 requirements) was too large for one phase; EVAL-06
  (removed-module cleanup, make test/validate green, README/SKILL.md
  updates) was grouped into Phase 18 rather than Phase 17 since it is the
  natural finish line for the whole rewrite, not just the inventory/recommend
  half. Cursor (Phase 21) and pi (Phase 22) live-validation stay their own
  standalone phases, each depending only on Phase 19 (not on each other or
  on Phase 20), per the spec's explicit "own phase, may run later, nothing
  depends on it" framing for both hosts.

### Pending Todos

- [2026-10-11] [skills] Execute the System One decision-skill plan (jev-fast-decision, 3 backends) — [todo file](.planning/todos/pending/2026-10-11-execute-system-one-decision-skill-plan.md)
- [2026-10-13] [agents] Add Cursor subagents pinned to non-fast composer-2.5 and grok — [todo file](.planning/todos/pending/2026-10-13-add-cursor-subagents-pinned-to-non-fast-composer-2-5-and-grok.md)
- [2026-10-14] [tooling] AGENTS.md quota-schedule rules and one-shot goal-prompt skill — [todo file](.planning/todos/pending/2026-10-14-agents-md-quota-schedule-rules-and-goal-prompt-skill.md)
- [2026-10-14] [skills] Wire jev-fast-decision cross-host discovery scaffolding — [todo file](.planning/todos/pending/2026-10-14-wire-jev-fast-decision-cross-host-discovery-scaffolding.md)
- [2026-10-18] [tooling] PreCompact hook pre-summarizes transcript chunks via the decision system — [todo file](.planning/todos/pending/2026-10-18-precompact-hook-pre-summarizes-chunks-via-decision-system.md)
- [2026-10-18] [tooling] Visible tool-advisory hooks (SessionStart, PreToolUse, PostToolUse) as setup knobs — [todo file](.planning/todos/pending/2026-10-18-visible-tool-advisory-hooks-pre-and-post-tool-use.md)
- [2026-10-24] [tooling] Make the ai-kit session hooks dynamic (worktree indexing advice, install-relative docs, compact metr… — [todo file](.planning/todos/pending/2026-10-24-make-the-ai-kit-session-hooks-dynamic-worktree-indexing-advi.md)
- [2026-10-30] [tooling] Unify the review/execute lane TOML, add effort and escalation, classify with jev — [todo file](.planning/todos/pending/2026-10-29-unify-review-execute-lane-toml-effort-escalation-and-jev-classification.md)
- [2026-10-31] [skills] Refactor execute-gsd and rules-agents (SJ-1, SJ-3) — [todo file](.planning/todos/pending/2026-10-31-refactor-execute-gsd-and-rules-agents-sj-1-sj-3.md)
- [2026-11-02] [verification] Pending live checks and owner decisions from v1.3 — [todo file](.planning/todos/pending/2026-11-02-pending-live-checks-and-owner-decisions-from-v1.3.md) — Needs ### Group 1: live checks still to do.
- [2026-11-02] [tooling] Tooling defects and skill-writing principle found at the v1.3 close-out — [todo file](.planning/todos/pending/2026-11-02-tooling-defects-and-skill-writing-principle-found-at-the-v1.md)
- [2026-11-06] [tooling] Low-risk review and judge notes left open by phases 28-31 — [todo file](.planning/todos/pending/2026-11-06-low-risk-review-and-judge-notes-from-phases-28-31.md)
- [2026-11-08] [tooling] Review notes left open by phase 32.1 — [todo file](.planning/todos/pending/2026-11-08-review-notes-left-open-by-phase-32-1.md)
- [2026-11-16] [runner] opencode free models, classification of the research findings and the checks still open — [todo file](.planning/todos/pending/2026-11-16-opencode-free-models-open-checks.md)
- [2026-11-16] [skills] spec-config wizard owner observations (catalog first, short choice, only chosen lanes written) — [todo file](.planning/todos/pending/2026-11-16-spec-config-wizard-owner-observations.md)
- [2026-11-17] [tooling] Wizard step for a component registry, cross-host install, self-update and scheduled updates — [todo file](.planning/todos/pending/2026-11-17-wizard-step-for-a-component-registry-cross-host-install-self.md)
- [2026-11-19] [tooling] Scan git projects and auto-update their project-local open-GSD install on a schedule — [todo file](.planning/todos/pending/2026-11-19-scan-git-projects-and-auto-update-project-local-open-gsd.md)
- [2026-11-20] [planning] Grok is not a cross-AI target: amend the 36, 37 and 38.1 specs and keep the grok code until Phase 39.1 — [todo file](.planning/todos/pending/2026-11-20-grok-is-not-a-cross-ai-target-amend-the-36-37-38-1-specs.md)
- [2026-11-20] [tooling] Keep every run ledger and resume state in a gitignored tmp folder inside the project — [todo file](.planning/todos/pending/2026-11-20-run-ledger-and-resume-state-in-gitignored-tmp.md)
- [2026-11-20] [tooling] Hand skills and MCP servers to cross-AI review and execute lanes by name, path or prose — [todo file](.planning/todos/pending/2026-11-20-skills-and-mcp-servers-for-cross-ai-lanes.md)

### Blockers/Concerns

*Archived 2026-11-22 (phase 38 close): the concerns history is in STATE-ARCHIVE.md.*

### Quick Tasks Completed

| # | Description | Date | Commit | Directory |
|---|-------------|------|--------|-----------|
| 261102-qrx | spec-discuss interactive path runs discuss with --analyze --all --batch | 2026-11-02 | 8e1bef6 | [261102-qrx-spec-discuss-interactive-path-runs-discu](./quick/261102-qrx-spec-discuss-interactive-path-runs-discu/) |
| 261104-cxr | split cross-ai runner e2e self-test into logic and runtime shards | 2026-11-04 | 5109f80 | [261104-cxr-split-cross-ai-runner-e2e-self-test-into](./quick/261104-cxr-split-cross-ai-runner-e2e-self-test-into/) |
| 261104-hzc | Apply test-time audit cuts 1-13 and the data-file mapper change | 2026-11-04 | 429bc0d | [261104-hzc-apply-test-time-audit-cuts-1-13-and-the-](./quick/261104-hzc-apply-test-time-audit-cuts-1-13-and-the-/) |
| 261106-n8k | close the open items left by the phase 28-31 run | 2026-11-06 | 320aafc..4c68491 | [261106-n8k-close-the-open-items-left-by-the-phase-2](./quick/261106-n8k-close-the-open-items-left-by-the-phase-2/) |
| 261106-tdq | wizard Choose shows one card per component kind, walked with Enter; header Step i of N | 2026-11-06 | 2acf64f | [261106-tdq-wizard-choose-one-card-per-kind-advanced](./quick/261106-tdq-wizard-choose-one-card-per-kind-advanced/) |
| 261106-tox | wizard help line lists every key from one table, same on both host panes, grouped when tall | 2026-11-06 | bd44cef | [261106-tox-wizard-help-line-lists-every-key-from-on](./quick/261106-tox-wizard-help-line-lists-every-key-from-on/) |
| 261106-tzg | wizard drops the Cursor spend-limit override; the alert fires at the limit read from Cursor | 2026-11-06 | 8e23e75 | [261106-tzg-wizard-drops-the-cursor-spend-limit-over](./quick/261106-tzg-wizard-drops-the-cursor-spend-limit-over/) |
| 261106-ua8 | wizard Choose shows frontmatter names and descriptions; three skills' descriptions made strict YAML | 2026-11-06 | a9f6b67 | [261106-ua8-wizard-component-names-and-descriptions-](./quick/261106-ua8-wizard-component-names-and-descriptions-/) |

### Roadmap Evolution

- Phase 15.1 inserted after Phase 15: Usage Metrics Dashboard UX/Perf Overhaul — 14 UX/perf/bug findings from live dashboard.html review (empty date col, family showing garbage tokens, session-group row dup, no pagination/virtualization causing browser freeze, filter bar unordered, missing runtime column, no launch detection, price always 0, no charts, no MUI styling) (URGENT)
- Phase 15.2 inserted after Phase 15: v1.2 tech debt cleanup from milestone audit (pyright typing, 15.1 WR-01/WR-02, 15.1 lint, resolved todos) (URGENT)
- v1.3 roadmap created 2026-09-23: Phases 16-22 derived from 31 v1.3
  requirements per the approved source spec's §10 delivery-phase split
  (Phase 17 split into 17/18 for size; cursor/pi kept as separate tail
  phases per the spec).
- Phase 16.1 inserted after Phase 16: Hardening: gate scope, sibling-first imports, security/correctness fixes from the 2026-10-13 audit; closes Phase 16
- Phase 18.1 inserted after Phase 18: One runtime model: (runtime, model) candidates, native_runtime removed
- Phase 24 added after Phase 23: Spec-and-discuss chain skill (learned from the tools-installer run, 2026-10-14)
- Phase 21.1 inserted after Phase 21: Cursor project-level subagent linking (AGT-02; D-01 spike: cursor CLI ignores ~/.cursor/agents)
- Phase 21.1 moved to backlog 999.7 (2026-10-18, owner decision: cursor is a secondary runtime; Phase 21 documents manual per-file linking)
- Phase 21.1 inserted after Phase 21: Atomic reusable decision-system skills (DEC-01..03); from the 2026-10-18 todos, owner-prioritized ahead of 22/23
- Phase 21.2 inserted after Phase 21: PreCompact pre-summary hook via the decision system (PCH-01..02); from the 2026-10-18 todos, owner-prioritized ahead of 22/23
- Phase 21.3 inserted after Phase 21: Visible tool-advisory hooks as setup knobs (ADV-01..04); from the 2026-10-18 todos, owner-prioritized ahead of 22/23
- Phase 25.1 inserted after Phase 25: Configurable soft backoff, session-reset ladder, upstream error pass-through and an evidence-based error catalog (owner request 2026-10-24)
- v2.0 roadmap created 2026-11-02: Phases 28-54 (31 phases, decimal 32.1-32.4 are the skill batches after
  the re-judge baseline) from 96 v2.0 requirements; order follows the owner's constraints in the
  milestone inputs (gates and flow first, removals before the baseline, rules before dist, hooks after
  playbooks, wake after the shared quota decision).
- Phase 47.2 inserted after Phase 47.1: Goal-prompt learns rails from sessions: proposes learned rails from the current and previous session, deduplicated against AGENTS.md and the generated block (owner request 2026-11-16)
- Phase 44.1 inserted after Phase 44: jev falls back to the host advisor on low confidence
- Phase 44.2 inserted after Phase 44: worked skills reach grade A (owner goal 2026-11-30: judges native Opus high + referee-one) (URGENT)

## Deferred Verification

| Phase | State | Resume |
|-------|-------|--------|
| 24 | human_needed (6/9 truths verified, 0 failed; code review fixed; skill-judge PASS r3 at 7fc3f03f with Opus 108 / my-referee-one 101 / my-referee-two 109; Nyquist partial; gates green incl. e2e-docker; shipped to main b686c7a; 2026-10-24) | owner runs the three behavior checks in 24-VERIFICATION.md (full chain on a fixture project, a no-backend run, the ledger and stop rule), ideally once in each run mode (`--auto` and interactive); polish in backlog 999.11; then `/gsd-verify-work 24` |
| 23 | human_needed (STL-01/02/05 complete, 0 gaps; security 57/58 + AR-23-04, Nyquist compliant; six gates green incl. e2e-docker; live check from the branch passed; 2026-10-24) | owner runs the 23-SPIKE.md kit S1-S7 (real Cursor login: payload capture, Dashboard responses, latency, debounce, token lifetime, included_usage_period, R12 live run), then `live/spike_check.py --record` and `--promote`; STL-03's real-response clause and STL-04 wait on it; owner decides D-12 (delete the POC credential .bak); then `/gsd-verify-work 23` |
| 22 | human_needed (automated part complete, 0 gaps; security 22/22, Nyquist 7/7; 2026-10-23) | owner runs `22-INTERACTIVE-PI.md` (C1 real RPC capture, S1-S5 interactive smoke, D9; L3a-L3c optional), then its `## Orchestrator close-out`; `live/check_pi_live.py` gates the label lift; until then the pi label stays `not live-validated` and the verdict `session-steer (static + mock evidence)`; EVAL-08 stays Pending; then `/gsd-verify-work 22` |
| 21.3 | human_needed (ADV-01..03 automatable criteria pass, 0 gaps; 2026-10-23) | owner runs the 21.3-LIVE.md matrix (L-C1..8 Claude Code, L-P1..4 pi) and the S-OC opencode spike (`opencode --standalone`) in a scratch HOME with an interactive login; `live/check_live.py 21.3-LIVE.md` must exit 0 (an S-OC pass needs a `/gsd-plan-phase 21.3 --gaps` opencode adapter plan first); then `/gsd-verify-work 21.3` |
| 21.2 | human_needed (automatable criteria pass, 0 gaps; 2026-10-23; S2 run headless on the machine install 2026-10-23, three live defects fixed in 9bcfb04/ea455dc, see 21.2-SPIKE.md S2) | owner runs live checks S3-S5 and the R9 measurements in a scratch HOME (interactive host login), then the 21.2-MEASUREMENTS.md close-out (`verdict.py`, `PRECOMPACT_VERDICTS`, ROADMAP/REQUIREMENTS amendments); until then every precompact row is `unmeasured` and default off; then `/gsd-verify-work 21.2` |
| 21.1 | human_needed (4/4 roadmap criteria, 0 gaps; 2026-10-23) | owner decides LIVE 6 (Laya accuracy_when_not_fallback 0.5 < 0.95, no calibrated winner) and the skill-judge UNRESOLVED (opencode lane: jev D8 11/15 + 2 Important, spec-discuss 1 Important; both clean-Opus rows pass); live TypeSafe/Zen checks need key + consent + budget; reinstall the global copy with `python3 tools/setup.py install --headless --skills jev-fast-decision --replace-existing`; then `/gsd-verify-work 21.1` |
| 21 | human_needed (5/5 roadmap criteria, 0 gaps; 2026-10-19) | uz runs `21-INTERACTIVE-CURSOR.md` steps 1-4; owner decides the skill-judge UNRESOLVED (pi 114 vs 116 baseline) after the pending re-judge on digest f0c43a5da52a587d; then `/gsd-verify-work 21` |
| 20 | human_needed (8/9 automated truths, 0 gaps; 2026-10-18) | uz runs `20-INTERACTIVE-OPENCODE.md`, then `/gsd-verify-work 20`; EVAL-05 stays Pending until then. The codex TUI run (EVAL-04) is deferred to backlog 999.6 (codex is a secondary runtime) |

Phase 16: 4/4 success criteria verified 2026-10-14; the one human item (real codex/pi host signal) is scheduled for Phases 20 and 22.

## Deferred Items

*Archived 2026-11-22 (phase 38 close): the milestone-close deferred items are in STATE-ARCHIVE.md.*

## Session Continuity

Last activity: 2026-12-14
Position: Tested code candidate `fba58c3` (tree `1e60dfe4048512355571ae05c8176cb47c98369d`) is in progress; `4c6a67b`, `0cc1716`, `2a4b9ed`, `049a58d` and public `1c071f4` are historical, and rollback checkpoint `checkpoint/v2-recovery-93ca6c9` remains unchanged. Recovery lanes are integrated; audit gaps, strict checks and owner/platform checks remain open. Review evidence through phase 54; phase 44.2 wave 12 verification is the next dependent closure.
Resume file: `goals/2026-12-13-v2-recovery.md`, the historical milestone audit and the linked phase 54 reports; the earlier goal file is historical.

## Operator Next Steps

- Reconcile current candidate evidence against the historical audit and phase 54 reports, including stale native verification, prior phases, archives and Herdr; record unresolved owner and platform limits without claiming acceptance.
- Reconcile the strict judge gate, remaining evaluation worlds and trigger checks; D-14 accepts recorded B grades only for phase 44.2. Resolve phase 52 scratchpad and phase 53 publication and host-discovery gaps.
- Follow `54-VERIFICATION.md` for remaining owner-attended checks and consent, including live Cursor acceptance. Phase 54 has no outstanding implementation plan; plan any newly established implementation gap before executing it.
- Run applicable final gates on the actual candidate before closure or push. The capability matches 0.3.2; unrelated real account access and future projects remain outside this run's authorization.
