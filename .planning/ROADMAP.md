# Roadmap: ai-kit

## Milestones

- ✅ **v1.0 Multi-CLI Foundation & Config Safety** — Phases 1.1–5 (shipped 2026-09-10)
- ✅ **v1.1 Agent Workflow Hygiene & Tooling Polish** — Phases 6–8.1 (shipped 2026-09-13)
- ✅ **v1.2 ai-kit Rules Skill Family** — Phases 9–15.2 (shipped 2026-09-23)
- ✅ **v1.3 GSD Curated Config v2** — Phases 16–27 (shipped 2026-10-31; owner items carried, see below)
- 🚧 **v2.0 Skill Refactor** — Phases 28–54 (in progress)

Phase numbering continues across milestone boundaries and is never reset. Integer `0`
and `999` are reserved by `gsd-core`'s phase-id parser as non-milestone sentinels
(`999.x` = Backlog).

## Phases

<details>
<summary>✅ v1.0 Multi-CLI Foundation & Config Safety (Phases 1.1–5) — SHIPPED 2026-09-10</summary>

- [x] Phase 1.1: Autonomous-Run Infrastructure (INSERTED) (1/1 plans) — completed 2026-09-09
- [x] Phase 1.2: Multi-CLI Runtime Foundation (4/4 plans) — completed 2026-09-09
- [x] Phase 2: Opencode Provider Management (2/2 plans) — completed 2026-09-09
- [x] Phase 3: Tool-Substitution Awareness Hook (2/2 plans) — completed 2026-09-09
- [x] Phase 4: Config Doctor (3/3 plans) — completed 2026-09-10
- [x] Phase 5: Usage Metrics Dashboard (6/6 plans) — completed 2026-09-10

Full details: `milestones/v1.0-ROADMAP.md` · phase dirs: `milestones/v1.0-phases/`

</details>

<details>
<summary>✅ v1.1 Agent Workflow Hygiene & Tooling Polish (Phases 6–8.1) — SHIPPED 2026-09-13</summary>

- [x] Phase 6: AGENTS.md Rules Checker Skill (3/3 plans) — completed 2026-09-11
- [x] Phase 7: Curated GSD Config Skill (4/4 plans) — completed 2026-09-11
- [x] Phase 8: Status-line Quota Color Refactor (1/1 plan) — completed 2026-09-10
- [x] Phase 8.1: Status-line Rate-Burn Pace Fix (INSERTED) (1/1 plan) — completed 2026-09-13

Full details: `milestones/v1.1-ROADMAP.md` · phase dirs: `milestones/v1.1-phases/`

</details>

<details>
<summary>✅ v1.2 ai-kit Rules Skill Family (Phases 9–15.2) — SHIPPED 2026-09-23</summary>

- [x] Phase 9: AGENTS.md Checker Prune (ai-kit-project-rules-agents) (2/2 plans) — completed 2026-09-14
- [x] Phase 10: Makefile Rules Checker (ai-kit-project-rules-makefile) (3/3 plans) — completed 2026-09-14
- [x] Phase 11: Pre-commit Rules Checker (ai-kit-project-rules-precommit) (4/4 plans) — completed 2026-09-14
- [x] Phase 12: Architecture Rules Checker (ai-kit-project-rules-arch) (3/3 plans) — completed 2026-09-14
- [x] Phase 13: Docker Rules Checker (ai-kit-project-rules-docker) (4/4 plans) — completed 2026-09-14
- [x] Phase 14: CI/CD Rules Checker (ai-kit-project-rules-cicd) (4/4 plans) — completed 2026-09-14
- [x] Phase 15: Rules Orchestrator (ai-kit-project-rules-all) (2/2 plans) — completed 2026-09-14
- [x] Phase 15.1: Usage Metrics Dashboard UX/Perf Overhaul (INSERTED) (5/5 plans) — completed 2026-09-21
- [x] Phase 15.2: v1.2 Tech Debt Cleanup (pre-close) (INSERTED) (1/1 plan) — completed 2026-09-23

Full details: `milestones/v1.2-ROADMAP.md` · phase dirs: `milestones/v1.2-phases/`

</details>

<details>
<summary>✅ v1.3 GSD Curated Config v2 (Phases 16–27) — SHIPPED 2026-10-31</summary>

- [x] Phase 16: ai_kit_spec Extensions (6/6 plans)
- [x] Phase 16.1: Hardening (INSERTED) (31/31 plans)
- [x] Phase 17: Curated-Config Inventory & Recommendation Engine (9/9 plans)
- [x] Phase 18: Cross-AI, Skills & Apply Pipeline (22/22 plans)
- [x] Phase 18.1: One runtime model (INSERTED) (22/22 plans)
- [x] Phase 19: Evaluation on Claude (10/10 plans)
- [x] Phase 20: Live Validation on Codex + Opencode (7/7 plans) — human_needed
- [x] Phase 21: Cursor Live Validation (7/7 plans) — human_needed
- [x] Phase 21.1: Atomic reusable decision-system skills (INSERTED) (7/7 plans) — human_needed
- [x] Phase 21.2: PreCompact pre-summary hook (INSERTED) (5/5 plans) — human_needed
- [x] Phase 21.3: Visible tool-advisory hooks (INSERTED) (8/8 plans) — human_needed
- [x] Phase 22: Pi Live Validation (7/7 plans) — human_needed
- [x] Phase 23: Host-split status line for Claude Code and Cursor CLI (18/18 plans) — human_needed
- [x] Phase 24: Spec-and-discuss chain skill (1/1 plan) — human_needed
- [x] Phase 25: Quota-aware cross-AI subprocess supervision (11/11 plans) — human_needed
- [x] Phase 25.1: Configurable cross-AI retry ladder and upstream error propagation (INSERTED) (15/15 plans) — human_needed
- [x] Phase 26: Session self-resume and OpenGSD quota rules (12/12 plans) — human_needed
- [x] Phase 27: One-shot goal and loop prompt skill (14/14 plans) — human_needed

**Carried to the owner (not done):** every `*-OWNER-CAPTURES.md` (phases 25, 25.1, 26, 27), the
interactive and live runs (20, 21, 21.2, 21.3, 22, 23), every `human_needed` verification, the
deferred skill-judge verdicts (`ai-kit-spec-goal-prompt` and `ai-kit-spec-config` UNRESOLVED; SJ-1,
SJ-2, SJ-3 deferred), the Phase 24 chain dry run, and `.planning/WINDOWS.md` entry 7. The full list
with paths is in the v1.3 entry of `MILESTONES.md`.

Full details: `milestones/v1.3-ROADMAP.md` · phase dirs: `milestones/v1.3-phases/`

</details>

### 🚧 v2.0 Skill Refactor (In Progress)

**Milestone Goal:** Turn ai-kit's skills into a smaller, re-judged and portable set: shared config, resilient
review and execute loops, one project-rules skill of event playbooks, and installs from a committed `dist/`;
every phase ends with something the owner can see.

Phases 28-32 are self-contained and meant to be specced and discussed before `/gsd-autonomous` runs the rest.
Decimal phases 32.1-32.4 are the skill batches that follow the re-judge baseline. Phase 30.1 was inserted on
2026-11-03 (Round 10) so the wizard's component cards exist before Phase 31 and later phases change the
component list. Phase 30.2 was split out of 30.1 on 2026-11-03, during 30.1's spec, for Cursor status-line parity. Phase 29.1 was split out of Phase 29 on 2026-11-03, during Phase 29's spec, when the owner
added superpowers plans and both PR-chaining backends: Phase 29 keeps the local folding step and the jev ladder,
29.1 the branches, pushes, PRs and merge chain. Phases 38.1, 45.1 and 47.1 were split out on 2026-11-03, when the ideas and rules audit added requirements that overloaded 38, 45 and 47. *(Phase 47.2 was inserted on 2026-11-16 by owner decision.)* *(Phases 44.3 and 44.4 were inserted on 2026-12-13 by owner decision, after 44.2 and before 45.)* Every phase that adds or changes a SKILL.md carries a judge-bar criterion citing JDG-04.

Each phase lists **Code anchors**: the existing files and symbols it changes or hooks into, the new files it
creates (`new:`), and the docs it must update (`docs:`). They were found with `codegraph explore` (replaced by codebase-memory-mcp in Phase 32.5) on
2026-11-03; "unknown until research" marks what the phase researcher must locate first.

- [x] **Phase 28: Fast, environment-proof gates** - Commit runs only the covering tests; push runs the full suites fast with fakes only (completed 2026-11-04)
- [x] **Phase 29: Logical-commit folding and the shared jev ladder** - Each finished GSD or superpowers plan becomes logical-feature commits; every caller chains jev as a black box (completed 2026-11-04)
- [x] **Phase 29.1: Stacked phase branches, chained PRs and the merge chain (INSERTED)** - Stacked branches, a push per plan, chained PRs and an owner-started merge chain (completed 2026-11-05)
- [x] **Phase 30: Phase-boundary index refresh, code-exploration rules and lens wiring** - codegraph (replaced by codebase-memory-mcp in Phase 32.5) sync, graphify rebuild and a changed-symbols brief at every phase boundary (completed 2026-11-06)
- [x] **Phase 30.1: Setup wizard, component cards and host status-line panes (INSERTED)** - One card per component kind, host-styled status-line panes, config doctor reachable from the wizard (completed 2026-11-06)
- [x] **Phase 30.2: Cursor status-line parity (INSERTED)** - Cursor status line brought back to the approved proof of concept and to Claude's look where the data allows (completed 2026-11-06)
- [x] **Phase 31: Removals and small defects** - Three skills and rtk gone, seven small known defects fixed *(amended 2026-11-03, 31 spec: seven items per DEF-01)* (completed 2026-11-06)
- [x] **Phase 32: Re-judge baseline** - One current-judge report for every kept skill, plus strict frontmatter and text checks (completed 2026-11-07)
- [x] **Phase 32.1: Batch 1, general small skills** - cst-refactor, markdown-to-pdf, spec-review-fixer and usage-metrics reach the bar; jev-fast-decision gets its JEV fixes and keeps its bar *(amended 2026-11-07, 32.1 D-01: owner batch scope "Narrow")* (completed 2026-11-08)
- [x] **Phase 32.2: Batch 2, spec review family** - checklist reaches the bar; spec-config and spec-execute get their fixes; spec-review deferred to Phases 39-40 *(amended 2026-11-07, 32.1 D-01)* (completed 2026-11-13)
- [x] **Phase 32.3: Batch 3, execution and session skills** - spec-execute-superpowers and session-wake keep their bar; one shared secret scanner; cross-ai deferred to Phases 37-38 *(amended 2026-11-07, 32.1 D-01)* (completed 2026-11-13)
- [x] **Phase 32.4: Batch 4, planning skills and the closing report** - goal-prompt, spec-discuss and curated-config keep their bar with their fixes; the closing report shows all 15 judged skills *(amended 2026-11-07, 32.1 D-01)* (completed 2026-11-13)
- [x] **Phase 32.5: codebase-memory-mcp replaces codegraph** - every live index, check, rule, lane guidance and doc uses codebase-memory-mcp; history unchanged; `.planning/` kept out of the index *(inserted 2026-11-14, owner decision; run with Phases 33-34 through `/gsd-autonomous`)* (completed 2026-11-14)
- [x] **Phase 33: One config design** - One neutral config.toml per layer with role-keyed lanes; review-spec.toml and the retry block migrate on their own; no foreign keys, runs without GSD *(rewritten 2026-11-14, owner decisions)* (completed 2026-11-15)
- [x] **Phase 34: jev backends by host and Laya calibration** - jev picks its backend per host from ai-kit's config; Laya measured against its floor (completed 2026-11-16)
- [x] **Phase 35: Model discovery and catalog** - spec-config lists every model on every host with honest source, usability and tier labels (completed 2026-11-20)
- [x] **Phase 36: spec-config as the hub** - Every spec skill chains spec-config; reviewers and executors kept apart with opt-in escalation (completed 2026-11-21)
- [x] **Phase 37: Shared runner options and session ids** - One runner for GSD cross-AI and ai-kit lanes, with per-call settings and resumable sessions (completed 2026-11-21)
- [x] **Phase 38: Runner hardening and run safety** - Idle watchdog, the Phase 25 cleanup, a run lock with a tree baseline, and a plan-versus-commits check before done (completed 2026-11-22)
- [x] **Phase 38.1: Runner error classification and retry policy (INSERTED)** - Wider error catalogue, stdout limit matching, router cooldowns and the owner's retry policy (completed 2026-11-23)
- [x] **Phase 39: Lane capability blocks and lens skills** - Each lane is told only the tools it really has; lens skills reach reviewers (completed 2026-11-23)
- [x] **Phase 39.1: Remove the grok runtime (INSERTED)** - The grok CLI runtime leaves detection, command building, the runner table, profiles, docs and tests; its models stay reachable through opencode, pi and cursor-agent *(inserted 2026-11-19, owner decision)*
- [x] **Phase 39.2: Spec-discuss branch strategy for stacked units (INSERTED)** - The spec-discuss skill and the fold tool give an orchestrator a clear way to know which branch holds which phase's documents and how to return to it, with checks *(inserted 2026-11-23, owner decision)*
- [x] **Phase 40: Resilient review sized by jev** - A failing lane no longer ends a review; jev sizes and classifies
- [x] **Phase 41: Superpowers adapter refactor with spec-config handoff** - One resume path, one stop path, session-model fallback, complete executor briefs
- [x] **Phase 42: Code review after execution and jev-picked executors** - Implementation is reviewed in a capped loop; jev picks the executor and lane transport (completed 2026-11-27)
- [x] **Phase 43: curated-config reads docs at the installed tag** - Version-pinned open-gsd docs and a grouped question cascade (completed 2026-11-28)
- [x] **Phase 44: curated-config writes the agreed settings** - Profile, routing, models, effort, skills and graphify flags written through gsd-tools (completed 2026-11-29)
- [x] **Phase 44.1: jev falls back to the host advisor on low confidence (INSERTED)** - A low-confidence jev answer (Laya or TypeSafe) goes to the host's advisor tool before the agent decides; scripted callers keep their rule-based default *(inserted 2026-11-23, owner request)* (completed 2026-11-30)
- [ ] **Phase 44.2: worked skills reach grade A (INSERTED)** - Every skill judged in loops 39.1 to 44.1 and left at grade B reaches grade A from both judges, native Opus (high) and referee-one *(inserted 2026-11-30, owner goal)* *(amended 2026-12-13: D-10, D-11, D-13 and D-14 recorded; plans 01-11 executed, plan 12 not closed)*
- [ ] **Phase 44.3: Worktree startup, trust the prior close (INSERTED)** - A new worktree initializes once, then starts work; indexes refresh in the background and on demand *(inserted 2026-12-13, owner decision)*
- [ ] **Phase 44.4: decisions-advisor replaces jev-fast-decision (INSERTED)** - One caller entry and an optional classifier; one setup ask, then a graceful skip *(inserted 2026-12-13, owner decision)*
- [ ] **Phase 45: Project rules, one skill and AGENTS.md only** - `ai-kit-project-rules` replaces seven skills, folds their assets, assesses in parallel and writes disjointly, and migrates Claude files into AGENTS.md for every host *(amended 2026-12-13, owner decision)*
- [ ] **Phase 45.1: Project rules, generated top rules and never list (INSERTED)** - The generated block's top rules, owner-talk, run and test rules and the never list, with reasons
- [ ] **Phase 46: Project rules, area runbooks** - Makefile, CI, README, per-stack runbooks, smart tests and container runbooks per verified capability *(amended 2026-12-13, owner decision)*
- [ ] **Phase 47: Project rules, development-loop playbooks and the quota decision** - Playbooks for session start, worktree created, end of unit, CI wait, PR review, delegation and quota; the personal verified cap only *(amended 2026-12-13, owner decision)*
- [ ] **Phase 47.1: Project rules, lifecycle playbooks (INSERTED)** - Requirement intake, audit, milestone close and worktree closed, with the same personal-cap rule *(amended 2026-12-13, owner decision)*
- [ ] **Phase 47.2: Goal-prompt learns rails from sessions (INSERTED)** - Always two blocks: a `/goal` that points at a file, plus the saved full instructions; optional GSD autonomous; fallback when the host has neither *(amended 2026-12-13, owner decision)*
- [ ] **Phase 48: Host hooks, spikes and status** - Host-hook facts recorded; `setup.py hooks status` shows what is on per host; the personal verified cap only *(amended 2026-12-13, owner decision)*
- [ ] **Phase 49: Host hooks, dispatcher and session hooks** - One dispatcher per host reads layered settings; toggling never rewrites a host config; the personal verified cap only *(amended 2026-12-13, owner decision)*
- [ ] **Phase 50: The 5-hour wake grid and limit capture** - Wakes armed on the 5-hour grid and before a session runs out; the next real usage limit captured; the personal verified cap only *(amended 2026-12-13, owner decision)*
- [ ] **Phase 51: Trustworthy notices and macOS** - Readable, checked desktop notices; launchd on macOS or a clear refusal; the personal verified cap only *(amended 2026-12-13, owner decision)*
- [ ] **Phase 52: Script ownership and a committed dist** - Every script owned; `dist/skills/` generated, committed and drift-checked; also depends on 47.2 and 51 *(amended 2026-12-13, owner decision)*
- [ ] **Phase 53: Install through npx skills and the README** - Headless per-host sync and documented installs
- [ ] **Phase 54: Owner-attended live checks and consent items** - Live checks, Cursor subagents, jev global marker and image questions, v1.3 housekeeping; also depends on 51 *(amended 2026-12-13, owner decision)*

## Phase Details

### Phase 28: Fast, environment-proof gates

**Goal**: The owner can commit and push without waiting on slow tests or tests that pass or fail depending on the caller's environment.
**Depends on**: Nothing (first v2.0 phase; it runs before the phase-branch flow of Phase 29 exists)
**Requirements**: GATE-01, GATE-02, GATE-03, GATE-04, GATE-05
**Code anchors**: `.pre-commit-config.yaml` (`unittest`, `unittest-wizard` hook stages); `tools/run_unittest_parallel.py` (`group_modules`, `hook_groups`, `main`, `worker_count`); `tools/gen_test_groups.py`; `Makefile`; `tests/test_gate_scope.py`; real host-binary callers `tests/test_ai_kit_spec_goal_prompt_evals.py`, `tests/gsd_curated_eval.py` *(amended 2026-11-03, 28 plan: the spec-step host trace found the evals module, not `_host`, making the 80 calls)*; runner self-test budgets in `skills/ai-kit-spec-review/references/cross-ai.mjs` (`budgetMs`, self-test cases); new: staged-file to test-module mapper (home unknown until research), structural test for real host-CLI calls; new: structural test that fails when a test reads a `.planning/` path (beside `tests/test_gate_scope.py`; home unknown until research); docs: AGENTS.md Testing, README testing section
**Success Criteria** (what must be TRUE):
  1. Committing a change to one module runs, in parallel, only the test modules that cover it (through imports and the runner's test lists), and the commit is refused when one of them fails. *(amended 2026-11-03, 28 D-01: 81 of 95 test modules reach code through path strings, `sys.path` inserts or subprocesses, not imports; the mapper is a name index over tests and their helpers, which includes imports)* *(amended 2026-11-03, 28 plan check iteration 2; decided 2026-11-03 by the autonomous run's orchestrator under the run prompt's gray-area rule (jev ladder low-confidence, own reasoning); the owner reviews it in the run report and may revert: a covering e2e module over the 60 s commit budget, or unrecorded, is named in a notice and run by a pre-push hook for the pushed commits instead)*
  2. The pre-push stage runs the full unit, arch and wizard suites in clearly less wall time than the 2.5 minutes measured on 2026-11-02; the before and after times are recorded, and no test calls a real host binary. *(amended 2026-11-03, 28 SPEC R3: re-measured at 184 s (core 162.9 s, wizard 21.0 s, 24 CPUs); the target is 60 s or less for both test hooks)*
  3. The suites give the same result from a plain terminal, from inside a host session, with no host CLI on PATH, from a long checkout path, with a custom TMPDIR and from outside a git repository; a structural test fails when a test calls a real host CLI.
  4. The runner's self-test passes under simulated host load because its budgets scale with load, while the real run limits are unchanged.
  5. A structural test fails when a test module reads a path under `.planning/`, and every test's data lives under `tests/`.

**Optional, not a requirement**: ai-kit is a desktop and CLI tool, so concurrency tests on its shared state (candidates: status-line caches and state files, the wake schedule, the jev answer log, two setup runs at once) are nice to have, never required (RULE-24's project-kind rule). The run lock (Phase 38) and the wake grid's no-double-arm check (Phase 50) keep their concurrency tests.
**Plans**: 9/9 plans complete in 8 waves *(revised 2026-11-03 per cross-AI review cycle 1: the stress run and the all-tier convergence run alone in wave 2; 28-06 lands before 28-05; revised 2026-11-03 per plan check iteration 2: commit budget for covering e2e modules in 28-07, which moves to its own wave after 28-05; revised 2026-11-03 per cross-AI review cycle 3: the push proof leaves local tags out, 28-02 and 28-07 split into four tasks each)*

Plans:
**Wave 1**
- [x] 28-01-PLAN.md — host-CLI tripwire, shared host fakes, baseline module env (prefix-built overrides scrubbed, tool caches forwarded); real Mermaid render to e2e (wave 1)
- [x] 28-03-PLAN.md — no-git e2e, long-path compose test and precompact clock pinned at their cause (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 28-02-PLAN.md — runner self-test ceilings scale with load per CPU (1..4x); floors and real limits pinned; runner deadline and process groups; exclusive stress run; all four tiers converge (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 28-04-PLAN.md — `make check-dogfood` live-project check (runner copy, both no-write guards), pre-push hook; curated-config tests and the matrix off the live project (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 28-06-PLAN.md — commit stage: staged-file mapper, `staged-tests` hook (commit stage only, e2e covering modules included), fail-safe full run (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 28-05-PLAN.md — archived test data to tests/fixtures; `.planning/` and host-CLI structural rules (wave 5)

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 28-07-PLAN.md — commit budget for covering e2e modules (over-budget ones deferred to the pre-push `deferred-e2e` hook); mapper selectivity and worst commit wait measured; both hooks' shape and shared machinery pinned (wave 6)

**Wave 7** *(blocked on Wave 6 completion)*
- [x] 28-08-PLAN.md — `make test-env-matrix` six-environment proof, sequential, report provenance checked, run identical (wave 7)

**Wave 8** *(blocked on Wave 7 completion)*
- [x] 28-09-PLAN.md — push timing (60 s target for the two test hooks) measured last on the final docs; AGENTS.md and README updated (wave 8)

**Cross-cutting constraints:**
- The core hook still runs before the wizard hook (test_core_hook_precedes_wizard_hook keeps holding)

### Phase 29: Logical-commit folding and the shared jev ladder

**Goal**: Every finished GSD or superpowers plan is folded into logical-feature commits by one reusable step that follows one written folding policy, and every caller reaches jev by chaining the `jev-fast-decision` skill as a black box.
**Depends on**: Phase 28
**Requirements**: FLOW-01, JEV-06
**Scope**: general — the folding step, its policy and the jev ladder serve any GSD or superpowers project through ai-kit's skills; ai-kit is the first user; fixtures are one GSD and one superpowers fixture project. *(amended 2026-11-03, 29.1 spec: ai-kit's flow is framework-neutral: the fold engine takes a unit's checkpoint (commit range, tested tip, feature candidates) through the unit contract of Phase 29.1 (FLOW-10); GSD and superpowers are its first two thin adapters, and another spec-driven system plugs in through the same contract)*
**Code anchors**: new: the folding step and its written folding policy (home unknown until research), its tree-equality check and old-tip backup tag; GSD plan end (`.claude/gsd-core/workflows/execute-plan.md`, executor task commits and the `docs({phase}-{plan})` commit) and superpowers plan end (`skills/ai-kit-spec-execute-superpowers/`, superpowers' finishing step); jev ladder caller now in `skills/ai-kit-gsd-spec-discuss/scripts/decide.py` (`ladder`, `detect`, `client_candidates`, `find_client`) -> owned by `skills/jev-fast-decision/` with one documented entry point; callers: `skills/ai-kit-spec-goal-prompt/scripts/gp_host.py` (`DECIDE_CLI`, `jev_status`), `gp_sections.py` (gray-area and report text), `tools/hooks/precompact_core.py` (`find_client`), `tools/hooks/claude_decision_probe.py`; tests `tests/test_ai_kit_gsd_spec_discuss.py`, `tests/test_jev_fast_decision.py`, goal-prompt tests; docs: `skills/jev-fast-decision/SKILL.md`, `reference.md`, `skills/ai-kit-gsd-spec-discuss/SKILL.md`, `references/decision-table.md`, `skills/ai-kit-spec-goal-prompt/SKILL.md`
**Success Criteria** (what must be TRUE):
  1. A finished GSD plan with two features, and a finished superpowers plan with two features, each end as two commits, grouped by jev's proposal or by the agent when jev is absent. Commits on main or on a branch whose PR has merged are never rewritten. The folding runs in a subagent that reports in five lines or fewer; before the swap the folded tip's tree equals the tested tree and the old tip carries a local backup tag, and no step uses `reset --hard` (fixture tests). *(amended 2026-11-03, 29 spec: commits already pushed to an unmerged phase or plan branch may be folded again; the push itself, with `--force-with-lease`, is Phase 29.1)*
  2. The folding policy is written once (logical-feature grouping, never one squash per plan or phase, the tree check before the swap, a local backup tag deleted when the PR merges, `--force-with-lease` only on unmerged branches, the primary remote only), the folding step implements it, and a doc-contract test pins each rule.
  3. The jev ladder is owned by `jev-fast-decision` and reached through one documented entry point; spec-discuss, the folding step, goal-prompt and the two hooks that use jev chain that skill and still finish when the skill or every decision backend is missing; no caller imports another skill's code or files; skill text treats jev as a black box (ask that skill and follow its SKILL.md; no backend, consent or probe detail; `needs_fallback` or no answer means the rule-based default decides).
  4. Every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation.

**Plans**: 16/16 plans complete

Plans:
**Wave 1**
- [x] 29-01-PLAN.md — fold engine tracer: checkpoint in, logical-feature commits out through a temp index, tree proof, backup tag, compare-and-swap; five-line report for every outcome (wave 1)
- [x] 29-02-PLAN.md — the one folding policy, its doc-contract check, the AGENTS.md pointer and the reset-hard arch rule (wave 1)
- [x] 29-03-PLAN.md — jev ladder moved into jev-fast-decision: `jev_review.py ladder` and `detect`, decide.py's tests re-pointed (wave 1)
- [x] 29-04-PLAN.md — precompact and decision-probe hooks find jev through the installed-skill lookup (wave 1)
- [x] 29-05-PLAN.md — tracked judge procedure and new-rubric baselines of the four changed skills on their unchanged text (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 29-06-PLAN.md — fold engine guards, own merge-backs, replay of later commits, full grouping rules, byte-exact messages (wave 2)
- [x] 29-07-PLAN.md — goal-prompt chains jev as a black box (wave 2)
- [x] 29-08-PLAN.md — jev-fast-decision documents its entry point, lookup and consent flow; new-shape evals and the generic evals test (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 29-09-PLAN.md — GSD and superpowers adapters and the status backstop (wave 3)
- [x] 29-10-PLAN.md — jev proposes the grouping through its entry point; the rules decide when it is absent, silent, old or wrong (wave 3)
- [x] 29-11-PLAN.md — spec-discuss becomes a black-box jev caller; decide.py deleted (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 29-12-PLAN.md — GSD capability at execute:wave:post, the fold SKILL.md, pi mirror (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 29-13-PLAN.md — superpowers adapter folds the finished plan before the finishing step; evals (wave 5)
- [x] 29-14-PLAN.md — new-shape evals for the fold skill and spec-discuss (wave 5)

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 29-15-PLAN.md — cross-skill structural rule with a frozen allowlist, lookup drift rule, black-box text test (wave 6)

**Wave 7** *(blocked on Wave 6 completion)*
- [x] 29-16-PLAN.md — JDG-04 judge of the five final SKILL.md texts and the verdict (wave 7)

**Cross-cutting constraints:** <!-- gsd:generated -->
- Skills dirs whose path contains a space are found and run (held-out edge test)

### Phase 29.1: Stacked phase branches, chained PRs and the merge chain (INSERTED)

**Goal**: Each GSD phase, and each superpowers plan, runs on its own branch stacked on the previous one, each finished plan is pushed, each unit has one PR chained on the previous one, and an owner-started merge chain moves main. *(amended 2026-11-03, 29.1 spec: through one framework-neutral unit contract with thin adapters; a hotfix reaches its target without entering the stack)*
**Depends on**: Phase 29 (the folding step). Inserted 2026-11-03 when Phase 29's spec split the remote half out of Phase 29.
**Requirements**: FLOW-02, FLOW-03, FLOW-05, FLOW-07, FLOW-10, FLOW-11
**Scope**: the branch, push, PR and merge-chain flow is general (any GSD or superpowers project, through ai-kit's skills), tested on one GSD fixture project and one superpowers fixture project; FLOW-05 and FLOW-07 are ai-kit dogfood, each with a general counterpart (CUR-04 in Phase 44; RULE-17 in Phase 47).
**Code anchors**: new: phase-branch stacking and per-plan push (home unknown until research); GSD branch creation in `.claude/gsd-core/workflows/execute-phase.md` (`handle_branching`: a new phase branch forks off `origin/<git.base-branch>`, an existing one is reused) and PR creation in `workflows/ship.md` (`--base`); `.planning/config.json` `git.*` branching keys, written through `.claude/gsd-core/bin/gsd-tools.cjs config-set`; `gh stack` (github/gh-stack) when installed, plain `gh pr create/edit --base` otherwise; new: the unit contract and its GSD and superpowers adapters (superpowers' `finishing-a-development-branch` push and PR options bypassed for a unit); new: hotfix start and stack cascade (`git rebase --update-refs`, `gh stack rebase`); GSD `worktree.baseRef` (`gsd-tools worktree set-baseref`) for stacked branches; new: merge-chain command; one-time push and PR consent in the personal `.aikit/` settings; `.planning/INGEST-CONFLICTS.md` (archived so `validate health` is clean); AGENTS.md Workflow ship rule with a new doc-contract test; docs: AGENTS.md Workflow, README
**Success Criteria** (what must be TRUE):
  1. A GSD phase runs on its own branch stacked on the previous phase's branch, and a superpowers plan on its own branch stacked on the previous plan's branch; each finished plan is pushed to it, and each unit has one PR opened against the previous unit's branch, through `gh stack` when it is installed and plain `gh` otherwise (the owner consents once per project to pushes and PRs from this flow, recorded in the personal ai-kit settings until revoked).
  2. Pushes go to the primary remote only and use `--force-with-lease`; main and any branch whose PR has merged are never force-pushed.
  3. An owner-started merge chain merges the PRs bottom-up with merge commits (never squash), retargets the next PR, fast-forwards local main and deletes the merged unit's local backup tags.
  4. In MVP mode on a main-only fixture project, the phase branch fast-forwards into main and main is pushed after each finished plan, with no PR and no review step.
  5. (ai-kit dogfood of CUR-04) ai-kit's `.planning/config.json` reads branch per phase, set through the project's `gsd-tools`, and the planning health check is clean (the v1.2 `INGEST-CONFLICTS.md` archived into the milestones archive).
  6. (ai-kit dogfood of RULE-17) AGENTS.md's Workflow section states how a finished phase ships: gates green on the phase branch, an installer dry run and the new hooks against a scratch HOME, then the install and a live re-check from the phase branch's tip; local main moves only when the stacked PRs merge; a doc-contract test pins it.
  7. Every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation.
  8. (added 2026-11-03, 29.1 spec) The flow knows only units, checkpoints and target branches through one documented contract; the GSD and superpowers adapters are thin, and a synthetic third adapter drives the whole flow in a fixture with no change to the flow's code (FLOW-10).
  9. (added 2026-11-03, 29.1 spec) A hotfix to a configured target branch merges ahead of an open stack without entering it; the stack is then rebased onto the updated trunk and pushed with `--force-with-lease`, and a conflict restores every branch *(amended 2026-11-03, 29.1 D-07: a conflict is first resolved by an agent keeping both sides' intent, GSD's planning files merged by content, and the gates run on the result; every branch is restored and the flow stops only when the resolution or the gates fail; the report names every resolved file and how)*; an owner-attended live check on a throwaway private GitHub repo proves both PR backends and the hotfix (FLOW-11).

**Plans**: 6/6 plans complete

Plans:
**Wave 1**
- [x] 29.1-01-PLAN.md — unit-flow engine core: contract, stack record, consent, start on the stack top, fold-then-push with bounds, draft PR and ready; forge fake and the four new test modules (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 29.1-02-PLAN.md — push at every checkpoint, both PR backends with one base rule, ready after verification, MVP fast path (wave 2)
- [x] 29.1-03-PLAN.md — stack cascade with agent conflict resolution, gated push and full restore, hotfix, owner-started merge chain (wave 2)
- [x] 29.1-04-PLAN.md — GSD hooks (guard and ship gates, start/checkpoint/ready steps), ai-kit's branching_strategy and clean health, check-dogfood (wave 2)
- [x] 29.1-05-PLAN.md — unit contract and adapter guide, the three skill texts, AGENTS.md ship rule with its doc-contract test, judge record (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 29.1-06-PLAN.md — synthetic third adapter full flow, structural rules, live-check script; owner-attended live check (wave 3)

### Phase 30: Phase-boundary index refresh, code-exploration rules and lens wiring

**Goal**: At every phase boundary the next phase's researcher, planner and executor see the symbols that changed and the documents that mention them, on whatever branch the work is on.
**Depends on**: Phase 29.1 *(amended 2026-11-03, 29 spec: the phase branches now arrive in 29.1)*
**Requirements**: FLOW-04, FLOW-06, DESIGN-01, LENS-01, FLOW-12, FLOW-13
*(Amended 2026-11-03: the global-sentence rewrite came from the 30 spec; the setup-dev tool installs came from 30 D-04, with code anchors `Makefile` `setup-env`/`dev` and AGENTS.md Commands.)*
**Code anchors**: new: phase-boundary step (`codegraph sync` (replaced by codebase-memory-mcp in Phase 32.5), graphify rebuild, changed-symbols brief; hook point in GSD's phase transition unknown until research); `graphify-out/` and a graphify exclude for `.planning/milestones/` (mechanism unknown until research); house rules in `skills/ai-kit-project-rules-agents/ai_kit_project_rules_agents/rules.py`; tool-advisor advice in `tools/hooks/advisor_core.py`, `tools/hooks/claude_tool_advisor.py`; new: graphify runbook (`docs/run-book/graphify.md`); lens wiring in `.planning/config.json` `agent_skills` and `workflow.ui_review` (set through `gsd-tools config-set`); docs: AGENTS.md Code Exploration, `.claude/cli-environment.md` *(amended 2026-11-03, 30 spec: the step lives in the unit-flow engine of Phase 29.1 and runs at the unit's start, `plan:pre` and `execute:wave:pre` of wave 1, since GSD's transition dispatches no hook; the exclude is a committed root `.graphifyignore`; new: ai-kit's worktree-created indexing hook (`post-checkout`); `agent_skills_security.trusted_global_roots`; the superpowers adapter `skills/ai-kit-spec-execute-superpowers/` carries the brief; `.claude/cli-environment.md` is gitignored and local-only, so it is not a deliverable)*
*(Amended 2026-12-13, owner decision, FLOW-15: the earlier automatic boundary-indexing claims below are historical, not the current startup contract. A new linked worktree is initialized once and startup trusts the prior close. Its post-checkout hook queues detached index refresh; index work does not block start, planning or the first wave. Recover missing or stale indexes at query time or explicitly with `fold.py index`. An optional manual boundary prepares the brief without rebuilding indexes; `flow_unit.py` supplies a brief fallback only when missing in a linked checkout. This does not reopen Phase 30.)*
**Success Criteria** (what must be TRUE):
  1. Closing a phase on its branch syncs the codegraph (replaced by codebase-memory-mcp in Phase 32.5) index and rebuilds the graphify graph with archived milestones excluded, with no commit to main needed. *(amended 2026-11-03, 30 spec: for every unit, at its start, before its planning and before its first execution wave, on its own branch; codegraph and graphify are created or refreshed automatically whenever their CLI is installed, and every new ai-kit worktree is indexed the same way without blocking git; superseded for startup and boundary indexing by FLOW-15 above)*
  2. The next phase's brief lists the new or changed symbols to hook into and the documents that mention them, and that phase's researcher, planner and executor read it.
  3. ai-kit's AGENTS.md, the current house rules and the tool-advisor hook's advice all say to explore code with codegraph (replaced by codebase-memory-mcp in Phase 32.5) when it is indexed and to keep graphify for GSD's document discovery.
  4. A runbook says how to build the graphify index (archived milestones excluded), when it refreshes (every phase boundary plus GSD's auto-update after commits) and how.
  5. `gsd-tools query agent-skills` shows `impeccable` for the UI researcher, checker and auditor, `ponytail` for the planner and plan checker and `ponytail-review` for the code reviewer, all as `global:` names; UI review is on; with a lens removed from a scratch home the agent runs and reports the missing lens.
  6. ai-kit's AGENTS.md states the design rule (simple is not easy; never a half-done feature or mediocre value to save a few uncomplicated steps; ponytail governs how code is built, reusing existing components and known design patterns before new code, not how much ships; MVP only shifts the weight), the ponytail and review lenses are briefed with it, and a doc-contract test pins the text.
  7. In a scratch HOME, install rewrites only codegraph's (replaced by codebase-memory-mcp in Phase 32.5) "indexing is the user's decision" sentence in the four synthetic global instruction files with a backup, a second run gives no diff, `--dry-run` writes nothing, and the config doctor reports the installer's wording when it is back. *(amended 2026-11-03, 30 spec: added, FLOW-12; code anchors `tools/setup.py`, `tools/config_doctor_checks.py`, `tools/config_doctor_appliers.py`, new: shared marked-block editor)*
  8. With the five flow tools missing and fake installers in a scratch HOME, `make setup-dev` installs the four that can install, reports the one that cannot and exits 0, and a worktree made with hooks uninstalled is still indexed at the next boundary point. *(amended 2026-11-03, 30 D-04: added, FLOW-13 and the resilient-indexing rule)*
  9. Every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04). *(amended 2026-11-03, 30 spec: added, renumbered 9 after FLOW-12 and FLOW-13; the superpowers adapter changes to carry the brief)*

**Plans**: 7/7 plans complete

Plans:
**Wave 1**
- [x] 30-01-PLAN.md — index engine: `fold.py index` (codegraph (replaced by codebase-memory-mcp in Phase 32.5), graphify, GSD copy), the post-checkout worktree hook with a detached runner, shared fakes, ai-kit's `.graphifyignore`
- [x] 30-02-PLAN.md — one code-exploration rule in AGENTS.md and R07/R08, the graphify runbook, the design rule, the setup-dev Commands line
- [x] 30-03-PLAN.md — setup rewrites codegraph's (replaced by codebase-memory-mcp in Phase 32.5) global sentence (headless flag, wizard Review item, doctor drift row) through a shared marked-block editor

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 30-04-PLAN.md — `fold.py boundary` and the unit brief: start, planning and wave-1 points, document mentions, worktree brief seeding
- [x] 30-05-PLAN.md — tool advisor codegraph (replaced by codebase-memory-mcp in Phase 32.5) advice (Bash, Grep, Glob) and `make setup-dev` with guarded tool installs

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 30-06-PLAN.md — GSD delivery: execute:wave:pre step, plan:pre planner contribution, lens wiring and lens brief, check-dogfood drift, judge set
- [x] 30-07-PLAN.md — superpowers delivery: wave-point boundary in the start block, the unit brief in every implementer brief

### Phase 30.1: Setup wizard, component cards and host status-line panes (INSERTED)

**Goal**: The owner opens the setup wizard and sees one card per component kind and a styled pane per status-line host, before later phases add or remove skills, agents, commands and hooks.
**Depends on**: Phase 28 (fast wizard suite). Inserted before Phase 31 because the removals, the project-rules merge (45), the host hooks (48-49) and dist (52-53) all change the component list.
**Requirements**: FEAT-01, FEAT-06, WIZ-01, WIZ-02, WIZ-03, WIZ-05
*(Requirements amended 2026-11-03 in the 30.1 spec: the Cursor parity requirement moved to Phase 30.2; the real-render preview requirement was added.)*
**Code anchors**: `tools/wizard_app.py` (`WizardApp._compose_choose`, `_render_choose`, `_choose_category_groups`, `_choose_component_row`, `_key_choose`, `_review_component_rows`, `WizardApp.CSS`, `_host_pane`, `_render_arrange_board`, `_chip`, `_adoption_gate_markup`, `_render_done`, `HostView`); `tools/setup.py` (`CATEGORIES`, `Selection`, `_build_wizard_context`, `_hook_selection_items`, `_host_view`, `_HOST_LABELS`, `current_segments`, `load_segment_inventory`, `cmd_config_doctor`, `launch_wizard`); `tools/segments_inventory.toml` (`hosts`); Cursor defaults `SPEC` in `tools/cursor_host.py` (source of the disabled chips unknown until research); `tools/config_doctor_app.py` (`ConfigDoctorApp`, `run_config_doctor`); tests `tests/test_wizard_app.py`, `tests/test_wizard_pty.py`, `tests/wizard_fixtures.py`, `tests/test_setup.py`; config doctor rows in `tools/config_doctor_checks.py` (Playwright MCP Chrome path decision); docs: README "The install wizard", `docs/wizard-redesign/mockup-textual.html`
**Success Criteria** (what must be TRUE):
  1. Run under `uv run` with a scratch HOME, the first screen shows one card per component kind (skills, agents, commands, hooks); a kind with nothing to install shows no card, and toggling and the Review counts work per card. *(amended 2026-11-07, owner request, 2acf64f: each card is its own screen walked with Enter and Esc, no tabs; the header reads "Step x of N")*
  2. The Claude status-line pane keeps today's layout with an orange accent background and "Claude Code" in bold; the Cursor pane uses a gray accent.
  3. ~~The Cursor pane has a toggle that keeps Cursor's own default status line; confirming with it on leaves the scratch `cli-config.json` without ai-kit's status line.~~ *(amended 2026-11-03, 30.1 spec: the state was backwards and the toggle is on both hosts)* Both host panes have an on/off toggle that starts at what is wired now; confirming with it off leaves the scratch host config without any `statusLine` (a foreign one removed only after it is shown, backed up and confirmed), and with it on wires ai-kit's. *(amended 2026-11-06, owner decision, 30.1 D-06: a foreign entry gets three states instead, keep current (the default; the scratch host config stays byte-identical), remove (no `statusLine` afterwards, so the host shows its own default) or customize with ai-kit (ai-kit's entry), the last two after it is shown, backed up and confirmed)*
  4. ~~Cursor's board shows no chip for a segment the Cursor status line cannot show, while a segment that is only switched off stays in the tray.~~ *(amended 2026-11-03, 30.1 spec: parity moved to Phase 30.2 as WIZ-04)* Each host's board preview is a real render through that host's renderer, titled with the host on screen, and the tray title does not say "disabled" (WIZ-05).
  5. The config doctor opens from the wizard, reusing `ConfigDoctorApp` and the existing engine with no second implementation. *(amended 2026-11-03, 30.1 spec: `d` on Done, Esc back to Done, one screen class; every apply refuses an unparseable file and backs up first)*
  6. A recorded owner decision says whether the config doctor gets a Playwright MCP Chrome path row; an added row uses the existing engine and its confidence labels. *(amended 2026-11-03, 30.1 spec: decided — the row and its apply write `env.PLAYWRIGHT_MCP_EXECUTABLE_PATH` to the flatpak Chrome wrapper in a scratch `settings.json` with a backup)*

**Plans**: 6/6 plans complete
Plans:
**Wave 1**
- [x] 30.1-01-PLAN.md — doctor applies refuse unparseable files and back up first (newest 10 kept); Playwright MCP browser row (wave 1)
- [x] 30.1-02-PLAN.md — config doctor body becomes one Screen shared by `--config-doctor` and the wizard (wave 1)
- [x] 30.1-03-PLAN.md — Choose tabs per kind, Review per card, global rules on `g`, real-render preview titled per host (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 30.1-04-PLAN.md — setup commit for the toggle (remove ours, keep foreign, backup-first foreign remove/replace), doctor factory injection (wave 2)
- [x] 30.1-05-PLAN.md — host band and `o` toggle replace the gate (three states on a foreign host), locked off board, Review outcomes, foreign modal, `d` on Done (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 30.1-06-PLAN.md — PTY toggle-off scenario, README wizard rewrite, mockup superseded note, orchestrator `uv run` capture (wave 3)
**UI hint**: yes

### Phase 30.2: Cursor status-line parity (INSERTED)

**Goal**: The Cursor status line looks like the proof of concept the owner approved and like Claude's on every aspect the hosts share. The phase starts from the proof of concept as the visual reference, traces why Phase 23's host-split implementation diverged from it (each difference lost, decided otherwise or never ported), and closes the gap; real data differences are flagged, never faked.
**Depends on**: Phase 30.1 (its real-render board preview shows this phase's icons and samples in the wizard). Inserted 2026-11-03 by Phase 30.1's spec, when the owner's "disabled chips" complaint turned out to be the Cursor preview not matching Claude's.
**Requirements**: WIZ-04
**Code anchors**: `tools/cursor_host.py` (`SEGMENTS`, `LAYOUT`, `SPEC`), `tools/cursor_segments.py` (`seg_cursor_included`, `seg_cursor_api`, `seg_cursor_extra`, `seg_cursor_reset`, `_colored`), `tools/cursor_payload.py` (`core_cursor_context`), `tools/cursor_quota.py`; `tools/common_segments.py` (`seg_path`, `seg_git_dirty`, `seg_model`, `seg_alt_term_dimensions`), `tools/common_probe.py` (RSS helpers), `tools/common_types.py` (`util_icon`, `util_gap_color`); Claude's reference `tools/claude_segments.py` (`util_rate_group_str`, `seg_alt_process_memory`, `seg_alt_time_ago`) and `tools/claude_probes.py` (`probe_rss_bytes`); `tools/segments_inventory.toml` (icons, Cursor samples); `tools/statusline-doctor.py`; the proof of concept on branch `archive/poc/cursor-statusline`: `tools/cursor-status-line-poc.py`, `tools/cursor-statusline-poc.toml.sample`, `tests/test_cursor_status_line_poc.py`, `docs/superpowers/plans/2026-10-11-cursor-statusline-poc.md`; the design `.planning/specs/2026-10-10-host-split-statusline-design.md` and its `-REVIEW.md`; Phase 23 archive `.planning/milestones/v1.3-phases/23-host-split-status-line-for-claude-code-and-cursor-cli/` (`23-CONTEXT.md` D-12 "the POC is reference only", `23-SPIKE.md`, `live/`); `tests/fixtures/cursor/payload_poc_redacted.json`, `tests/fixtures/sample-input-cursor.json`; todo `.planning/todos/pending/2026-10-12-promote-cursor-statusline-poc-into-999-4.md`; tests `tests/test_cursor_*.py`, `tests/test_arch.py` (host-family rules); no screenshots of the proof of concept were found in the branch or the archive (unknown until research); docs: README status-line section
**Success Criteria** (what must be TRUE):
  1. A recorded trace lists each visual difference between the proof of concept and the shipped Cursor status line, classes it as lost, decided otherwise (naming the Phase 23 decision) or never ported, and records whether it is closed or kept.
  2. Every Cursor segment shows an icon in the real render and in the wizard preview; the five shared segments carry the same icon on both hosts.
  3. A Cursor process-memory segment uses Claude's calculation and finds the Cursor CLI process by its program path; its label says unverified until a live Cursor session confirms it. *(amended 2026-11-03, 30.2 D-02: by its command line or its program path; live, the process is named `MainThread`, runs `<cursor-agent>/versions/<v>/node`, with `cursor-agent` in its command line)*
  4. Cursor's quota segments use Claude's ramp and window format where Cursor's data allows; each real data difference (one monthly billing cycle, no hourly window) is flagged visibly on the line or in the doctor, never filled with invented values.
  5. `alt_term_dimensions` never shows a 0 row count on Cursor.
  6. Cursor's inventory samples match its renderer (no borrowed Claude samples), so the wizard's fallback preview agrees with the real render.
  7. With the Cursor CLI installed and logged in, an owner-attended live Cursor run from the phase branch tip is recorded and closes Phase 23's S7 visual check; without it, the check and the wizard render Cursor's sample data through the real renderer, labelled sample data; nothing installs Cursor. *(added 2026-11-03, 30.2 SPEC R11 and D-08)* *(amended 2026-11-06, owner: the orchestrator runs the live Cursor check once at verification and records what ran and the `cli-config.json` modified time before and after)*
  8. The extra-spend alert (amount in bold red) fires when extra spend reaches its threshold; the threshold defaults to the spend limit set on Cursor's platform (read from ai-kit's Cursor quota cache, labelled inferred), the wizard shows that limit read-only with an optional dollar override stored in the Cursor TOML, invalid values are refused, and with no limit and no override there is no alert. *(added 2026-11-03, 30.2 SPEC R12 and D-03; amended 2026-11-06, owner: read the limit from Cursor instead of typing it, 30.2 D-12)* *(amended 2026-11-07, owner request, 8e23e75: the dollar override is removed; the alert always uses the limit read from Cursor and the wizard keeps only the on/off toggle)*

**Plans**: 5/5 plans complete
- [x] 30.2-01-PLAN.md
- [x] 30.2-02-PLAN.md
- [x] 30.2-03-PLAN.md
- [x] 30.2-04-PLAN.md
- [x] 30.2-05-PLAN.md

### Phase 31: Removals and small defects

**Goal**: `ai-kit-spec-execute-gsd`, `ai-kit-opencode-providers`, `mermaid-audit` and rtk are gone and the known small defects are fixed, so the baseline judges and later vendors only kept skills.
**Depends on**: Phase 28, Phase 30.1 (the component cards are in place before the component list changes), Phase 30.2 *(amended 2026-11-03, 30.1 spec: 30.2 inserted before 31)*
**Requirements**: RMV-01, RMV-02, RMV-03, RMV-04, DEF-01
**Code anchors**: remove `skills/ai-kit-spec-execute-gsd/`, `skills/ai-kit-opencode-providers/`, `skills/mermaid-audit/` with `tests/test_ai_kit_spec_gsd*.py`, `tests/test_ai_kit_opencode_providers.py`, `tests/test_mermaid_style.py`, `pyproject.toml` and `tests/test_gate_scope.py` entries; execute router `skills/ai-kit-spec-execute/` (`SKILL.md`, `detect_framework.py`); stale links via `tools/setup.py` (`stale_link_candidates`, `prune_stale`); providers references in `tools/setup.py`, `tools/config_doctor_readers.py`, `tools/config_doctor_appliers.py`, `skills/ai-kit-usage-metrics/ai_kit_usage_metrics/{paths,raw_store}.py`; `skills/markdown-to-pdf/scripts/render_mermaid.py`; rtk in `ai_kit_usage_metrics/{capture_rtk,cli,dashboard,refiner,refined_store,paths}.py`, `tools/config_doctor_{checks,readers}.py`, `skills/_shared/ai_kit_rules_common/tool_presence.py`, `ai_kit_project_rules_agents/rules.py`; DEF-01 targets `tools/setup.py` `PI_SKILLS`/`_pi_entries`, `skills/ai-kit-gsd-spec-discuss/scripts/edge_floor.py`, `skills/ai-kit-spec-goal-prompt/scripts/goal_prompt.py` (detect), `ai_kit_spec/routing.py` docstring, `ai_kit_spec/detection.py` `RUNTIMES` drift; new: rtk-mention test, runtime-list drift test; code only the removed adapter used: `ai_kit_spec/runner_dispatch.py` (`project_runner_command` guidance prepend, `PROJECT_GUIDANCE_PATH`), curated-config `cross_ai_build.py` (the `cross-ai-guidance.md` it writes), `ai_kit_spec/gsd_tools.py` (`prior_value`); the rtk mention in AGENTS.md Tools and Stack; docs: README skills table, AGENTS.md (`.claude/cli-environment.md` link), `skills/ai-kit-spec-execute/SKILL.md`, `skills/ai-kit-spec-config/SKILL.md`, `skills/ai-kit-usage-metrics/SKILL.md`
**Success Criteria** (what must be TRUE):
  1. The three removed skills are absent from `skills/`, the tests, the runner's test lists, the README and the docs; asking the execute router to run a GSD plan points to `/gsd-execute-phase`; the installer removes their stale links in a scratch home. Code only the removed adapter used (the runner guidance prepend, `PROJECT_GUIDANCE_PATH`, the `cross-ai-guidance.md` curated-config writes, `gsd_tools.prior_value`) is gone too.
  2. spec-config reports a stale opencode provider the way the removed providers skill did.
  3. A test fails on any rtk mention outside history files, and the tree passes it (tool lists, guidance, house rules, config-doctor advice and usage-metrics sources), including the house rule that recommends rtk and AGENTS.md's Tools and Stack section.
  4. Each of the seven listed small defects has a fix and a regression test (for example: pi's install includes the wake and cross-AI skills, a drift test ties the hand-copied runtime lists to the runtime table, AGENTS.md no longer links a gitignored file).
  *(amended 2026-11-03, 31 spec: code anchors corrected — only the `prior_value` and execute-gsd SKILL.md cases of `tests/test_ai_kit_spec_gsd_tools.py` go, since it tests the kept `gsd_tools`; the guidance file is written by curated-config `cross_ai_script.py` and `cli.py --guidance-file`, not `cross_ai_build.py`; `.pre-commit-config.yaml` also lists the removed tests; criterion 3's rtk test exempts usage-metrics' rtk reader, which keeps reading existing data; the installer fix also covers alias spellings and checkout runs (DEF-01 amended))*
  5. Every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation.

**Plans**: 6/6 plans complete
Plans:
**Wave 1**
- [x] 31-01-PLAN.md — execute router hands GSD plans to `/gsd-execute-phase`; `ai-kit-spec-execute-gsd` and the guidance code it alone used removed (R1, R2)
- [x] 31-02-PLAN.md — spec-config's `check-providers` reports stale opencode providers with a read-only JSONC fallback (R5)
- [x] 31-03-PLAN.md — installer compares resolved paths, uses its own checkout, headless installs prune dead links (R6, R8)
- [x] 31-04-PLAN.md — check-dogfood edge-floor guard with 25.1/30.1 rows, goal-prompt `@file:`, routing docstring, runtime-list drift test (R10-R13)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 31-05-PLAN.md — `ai-kit-opencode-providers` and `mermaid-audit` removed; the last docstrings naming the GSD adapter reworded; pi variable wording; curated-config evals (R3, R4, R9, R1 completion)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 31-06-PLAN.md — rtk removed everywhere with a tracked-file ban, R05 retired, doctor row gone; AGENTS.md link test (R7, R14)

### Phase 32: Re-judge baseline

**Goal**: The owner has one current-judge report for every kept skill, which sets the work of the batch phases, and every SKILL.md passes strict frontmatter and history-free text checks.
**Depends on**: Phase 31, Phase 29 (shared jev client, used for JDG-06's judge count)
**Requirements**: JDG-01, JDG-02, JDG-04, JDG-05, JDG-06, JDG-07, JDG-08
**Code anchors**: every `skills/*/SKILL.md`; judge scripts to promote from `.planning/research/2026-11-02-next-milestone/p27-judge-scripts/` (`gates.sh`, `build_report.py`, `digest.py`); new: tracked verdict checker under `tools/` (name unknown until research), strict frontmatter test, skill-text history test, re-judge report; jev score through the Phase 29 shared client; AGENTS.md skill-judge rule (round cap, refute by running, one-line behaviour-not-history rule); the verdict checker's repo-root resolution and round count; docs: AGENTS.md skill-judge rule
**Success Criteria** (what must be TRUE):
  1. A re-judge report scores each of the 15 kept skills with the current judge (two judges chosen from what the environment offers, native opus at xhigh as fallback); old /120 scores appear only as history, and the seven project-rules skills are listed as excluded because they are being replaced; the judge prompt embeds the rubric and its cited spec sources and states one reading of the flat `tests/test_*.py` layout and of skills without `scripts/`, the same for every skill. *(amended 2026-11-07, owner decision: the 16 non-rules skills are kept, 15 judged; `ai-kit-commit-fold` is listed as excluded beside the seven project-rules skills because it is temporary and Phase 45 absorbs it (RULE-27); the judge prompt states the test layout criterion 8 decides)*
  2. The verdict checker is a tracked tool that takes the skill and judge lists as arguments, and it names no referee, resolves the repository root itself (the same digest from a sub-folder) and reports the round count.
  3. The report shows for each skill why one or two judges ran: deterministic signals plus jev's score, a floor of one, two when the last verdict sat within judge noise of a grade boundary or had a high finding. *(amended 2026-11-07, 32 spec and owner confirmation: the boundary is the bar's pass boundary at 80, within the recorded 7-point judge variation, 73.0 to 87.0 inclusive (SPEC R4, JDG-06))*
  4. A strict frontmatter check (strict YAML, 1,024-character description cap, matching what `npx skills` accepts) passes on every SKILL.md in the tree.
  5. A text check fails on tool versions, dates or observation logs in a skill's main flow, a hardcoded referee name, or shipped text pointing into a planning folder; every kept skill passes it, with provenance in a trailing evidence section; ai-kit's AGENTS.md states the rule in one line.
  6. AGENTS.md's skill-judge rule caps a judge loop at a stated number of rounds and requires a disputed finding to be refuted by running the code; the verdict checker flags a loop past the cap.
  7. The judge bar (JDG-04) is recorded per judged skill, and every later phase that adds or changes a SKILL.md has a success criterion that cites it.
  8. The phase 32 spec records where tests live (flat `tests/test_*.py` or `tests/skills/<name>/`, as the skill-judge rubric expects), decided by a spike that measures the cost of moving them on the parallel runner, the gate-scope test, the staged mapper and the recorded e2e times; evals stay in each skill's `evals/` folder per the Agent Skills standard, and Phase 52 trims them from the shipped copy (DIST-01). *(added 2026-11-07, owner decision)* *(amended 2026-11-07, 32 spec: the spike chose the flat layout (32-SPEC Background and R1); a guard test fails on a test module in a `tests/` subfolder, where the runner never discovers it)*

**Plans**: 9/9 plans complete in 5 waves
Plans:
**Wave 1**
- [x] 32-01-PLAN.md — `tools/judge_loop.py` `prompt`, `ingest`, `check` for one lane end to end; the judge prompt embeds the skill-judge package; the native judge at xhigh effort (R2, R5 part)
- [x] 32-02-PLAN.md — check-dogfood JDG-04 citation guard; stray test-module guard in the gate-scope test (R10, R1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 32-03-PLAN.md — history-text test (dates, versions, run logs) with the kept skills' text moved into evidence sections; AGENTS.md round cap, refute-by-running and behaviour-not-history lines (R9 part, R6 doc)
- [x] 32-04-PLAN.md — `pool` from sentinel probes and `count` from deterministic triggers plus an advisory jev score (R3, R4)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 32-05-PLAN.md — history-text pointer rules over every shipped skill Markdown file, with the pointers removed (R9 pointer part)
- [x] 32-06-PLAN.md — strict frontmatter gate with a PyYAML cross-check and a one-time npm `yaml` comparison (R8)
- [x] 32-07-PLAN.md — `report` and the full `check` (round cap, refutations, worst-judge bar, count recomputation); check-dogfood runs it; docs (R5, R6, R7 tooling)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 32-08-PLAN.md — the baseline judge run: probes, pool, counts, external lanes and orchestrator-run native lanes into staging records under `tmp/` (R3, R4, R7 run)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 32-09-PLAN.md — publish the records to `.planning/judge/`, generate `REJUDGE.md`, check with every skill current, one commit (R7)

### Phase 32.1: Batch 1, general small skills

**Goal**: `cst-refactor`, `markdown-to-pdf`, `jev-fast-decision`, `ai-kit-spec-review-fixer` and `ai-kit-usage-metrics` reach the judge bar with new-shape evals and tests. *(amended 2026-11-07, 32.1 D-01, owner batch scope "Narrow": the four below-bar skills no later phase touches (`cst-refactor`, `markdown-to-pdf`, `ai-kit-spec-review-fixer`, `ai-kit-usage-metrics`) reach the bar with new-shape evals and tests; `jev-fast-decision`, already at the bar (87.2 B), gets only its JEV-02, JEV-08 and JEV-09 fixes and keeps the bar)*
**Depends on**: Phase 32
**Requirements**: JEV-02, JEV-08, JEV-09
*(JEV-08 and JEV-09 were added 2026-11-07 from the owner's decisions on `.planning/research/2026-11-07-jev-vs-typesafe-ai.md`.)*
**Code anchors**: `skills/cst-refactor/`, `skills/markdown-to-pdf/`, `skills/jev-fast-decision/` (`SKILL.md`, `reference.md`, `scripts/jev_review.py` Zen rung `ZEN_KEY_FILE`, receipts, `backends/`; the pinned doc links in `tests/test_jev_fast_decision.py`), `skills/ai-kit-spec-review-fixer/`, `skills/ai-kit-usage-metrics/`; new: `evals/evals.json` and trigger queries per skill, unit tests; docs: each SKILL.md *(amended 2026-11-07, owner decision, 32.1 D-23: also `pyproject.toml`'s dev group and `uv.lock` (LibCST, dev only, after the package-legitimacy gate) and `tools/run_unittest_parallel.py` `UNIT_UV_MODULES` for the cst-refactor behaviour tests)*
**Success Criteria** (what must be TRUE):
  1. Each of the five skills has `evals/evals.json`, about 20 trigger queries (half near-misses) and tests that run in the unit tier. *(amended 2026-11-07, 32.1 D-01: the four below-bar skills gain them; `jev-fast-decision` already has them and keeps them passing)* *(amended 2026-11-07, owner decision, 32.1 D-23: `cst-refactor`'s tests include behaviour tests that run its template with LibCST, a dev-only dependency, in the unit tier's uv group)*
  2. The re-judge report shows each of the five with no critical or high finding, or grade B or better, and no regression beyond judge variation. *(amended 2026-11-07, 32 spec: this criterion is the judge bar, JDG-04)* *(amended 2026-11-07, 32.1 D-01: a loop 32.1 re-judge covers only the skills this phase changes, with the judges from config; each of the four reaches the bar, and `jev-fast-decision` keeps it with no regression beyond judge variation)*
  3. `jev-fast-decision`'s skill text, scripts and tests no longer mention OpenCode Zen.
  4. `jev-fast-decision`'s SKILL.md has "read X when Y" pointers instead of "Required reading": the official `typesafe:typesafe-ai` skill's doc flow when it is installed (docs index, changelog, models page otherwise), for a new item shape, a new TypeSafe feature or a stale-looking capability fact; the Jev 1.14 facts are current, receipts record the versioned model id, nothing installs the official skill, and a doc-contract test pins the pointers (JEV-08). *(added 2026-11-07)*
  5. `jev-fast-decision`'s reference.md has a "Writing an item" section with the observable-judgment rule, the topics never to ask about (arithmetic, counting, dates, double negatives), the reordered re-ask for a close choice, a no-match option and the cheap yes/no screen before an expensive step, each pinned by a doc-contract test (JEV-09). *(added 2026-11-07)* *(amended 2026-11-07, 32.1 spec R9-R10: the section also warns about ai-kit's own size guards (a TypeSafe batch state over 8,000 characters, a Laya item over 2,000, comes back with every answer forced and `needs_fallback`; TypeSafe documents 64k tokens per request, so the 8,000 figure is ai-kit's guard, not a TypeSafe limit), and a stub test pins that behaviour; the client keeps one request per batch (owner decision 2026-11-07, 32.1 D-24: no batch split))*

**Plans**: 9/9 plans complete

Plans:
**Wave 1**
- [x] 32.1-01-PLAN.md — jev-fast-decision: remove OpenCode Zen, report leftover settings (wave 1)
- [x] 32.1-02-PLAN.md — ai-kit-usage-metrics: runnable lookup under the drift test, failure branch, evals (wave 1)
- [x] 32.1-03-PLAN.md — cst-refactor: real outcomes, validation loop, stdlib contract test, evals (wave 1)
- [x] 32.1-04-PLAN.md — judge_loop: prior-loop base for count and check, 7.0-point regression limit (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 32.1-05-PLAN.md — jev-fast-decision: docs pointer, Jev facts, versioned receipts, "Writing an item", guard warning (wave 2)
- [x] 32.1-06-PLAN.md — markdown-to-pdf: local assets, exit 4, one pinned backend order, evals (wave 2)
- [x] 32.1-07-PLAN.md — ai-kit-spec-review-fixer: one rule set, four Status values, doc-contract test, evals (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 32.1-08-PLAN.md — LibCST dev dependency (owner package gate) and cst-refactor behaviour tests (wave 3, off the critical path)
- [x] 32.1-09-PLAN.md — loop 32.1 re-judge of the changed skills, records, report and bar table (wave 3)

**Cross-cutting constraints:** <!-- gsd:generated -->
- SPEC R1 concurrency: evals are static files read by a read-only test, so the shape test runs beside other modules
- SPEC R1 adjacency, empty, encoding, ordering: near-miss negatives never share text with a positive; an eval with no input carries `"files": []`; lengths and duplicates compare Python str values; order carries no meaning

### Phase 32.2: Batch 2, spec review family

**Goal**: `ai-kit-spec-review`, `ai-kit-spec-review-checklist`, `ai-kit-spec-config` and `ai-kit-spec-execute` reach the judge bar with new-shape evals and tests, and the cheap-execution ranking works again. *(amended 2026-11-07, 32.1 D-01, owner batch scope "Narrow": only `ai-kit-spec-review-checklist` (75.2 C) reaches the bar here, with its Markdown scenarios converted to new-shape evals; `ai-kit-spec-review` (75.2 C) is deferred to Phases 39-40, which change its SKILL.md, together with converting its Markdown scenarios; `ai-kit-spec-config` and `ai-kit-spec-execute`, already at the bar, get only the HUB-04 and DEF-09 fixes)* *(amended 2026-11-08, 32.2 spec: live check: the HUB-04 and DEF-09 changes live in `ai-kit-spec-review`'s package and in other skills' Python, none inside `ai-kit-spec-config` or `ai-kit-spec-execute`, so both stay unchanged in this phase)*
**Depends on**: Phase 32
**Requirements**: HUB-04, DEF-09
*(DEF-09 was added 2026-11-07 at the Phase 32 close-out.)*
**Code anchors**: `skills/ai-kit-spec-review/` (`SKILL.md`, `evals/`), `skills/ai-kit-spec-review-checklist/`, `skills/ai-kit-spec-config/`, `skills/ai-kit-spec-execute/`; cheap-execution ranking in `skills/ai-kit-spec-review/ai_kit_spec/model_ranker.py` (`mechanical` weights and `coding_index` floor) and `references/ranking-weights.toml`; new: evals, null-index catalog fixture; docs: each SKILL.md
**Success Criteria** (what must be TRUE):
  1. Each of the four skills has `evals/evals.json`, about 20 trigger queries (half near-misses) and tests that run in the unit tier. *(amended 2026-11-07, 32.1 D-01: `ai-kit-spec-review-checklist` gains them; `ai-kit-spec-config` and `ai-kit-spec-execute` keep theirs passing; `ai-kit-spec-review` gains them in Phases 39-40)*
  2. The re-judge report shows each of the four with no critical or high finding, or grade B or better, and no regression beyond judge variation. *(amended 2026-11-07, 32 spec: this criterion is the judge bar, JDG-04)* *(amended 2026-11-07, 32.1 D-01: the loop 32.2 re-judge covers only the skills whose SKILL.md this phase adds or materially changes, as JDG-04 reads; `ai-kit-spec-review-checklist` reaches the bar, and `ai-kit-spec-config` or `ai-kit-spec-execute`, when its SKILL.md changes, keeps it with no regression beyond judge variation; the HUB-04 and DEF-09 code changes inside `ai-kit-spec-review`'s package do not bring `ai-kit-spec-review` into the loop, and it is not brought to the bar here)*
  3. The cheap-execution ranking returns candidates from a catalog fixture where Artificial Analysis gives null coding and agentic indexes.
  4. No runtime label or docstring in `skills/ai-kit-spec-review/ai_kit_spec/detection.py` names a planning file (today `20-SMOKE-OPENCODE.md`, `21-SMOKE-CURSOR.md` and `20-SMOKE-CODEX.md`, with `tests/test_ai_kit_spec_runtimes_table.py` pinning `21-SMOKE-CURSOR.md`), and a test fails when a string literal in shipped skill Python code names a file under a planning folder, which the Markdown-only history-text check of Phase 32 does not cover (DEF-09). *(added 2026-11-07, Phase 32 close-out)* *(amended 2026-11-08, 32.2 D-05: the guard reads string literals and comments in every tracked skill Python file, the project-rules skills included; live scan: 24 literal hits in 10 files across spec-review, curated-config, goal-prompt and project-rules-makefile, and 5 comment hits, all fixed in this phase)* *(amended 2026-11-08, 32.2 planning recount: 25 literal matches (24 file names, 1 folder name) in 11 files and 5 comment hits in 3 files; two plan and summary file names in `ai-kit-usage-metrics` that the shared patterns miss are fixed by hand)*

**Plans**: 5/5 plans complete

Plans:
**Wave 1**
- [x] 32.2-01-PLAN.md — per-call `mechanical` floor so a null-index catalog ranks (HUB-04), wave 1
- [x] 32.2-02-PLAN.md — detection.py labels and every shipped-Python planning-file name fixed, AST and tokenize guard (DEF-09), wave 1
- [x] 32.2-03-PLAN.md — checklist marker table, never-ask rule, archetype Failure line, bare Issues Found template, doc-contract test module, wave 1

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 32.2-04-PLAN.md — checklist new-shape evals and trigger queries, wave 2

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 32.2-05-PLAN.md — loop 32.2 re-judge of the checklist and the bar record (JDG-04), wave 3

### Phase 32.3: Batch 3, execution and session skills

**Goal**: `ai-kit-spec-execute-superpowers`, `ai-kit-cross-ai` and `ai-kit-session-wake` reach the judge bar with new-shape evals and tests, and the four secret-scanner copies become one. *(amended 2026-11-07, 32.1 D-01, owner batch scope "Narrow": `ai-kit-spec-execute-superpowers` (86.4 B) and `ai-kit-session-wake` (87.2 B) keep their bar with only the DEF-02 change; `ai-kit-cross-ai` (76.8 C) is deferred to Phases 37-38, which change its SKILL.md)*
**Depends on**: Phase 32, Phase 29 (shared jev client)
**Requirements**: DEF-02
**Code anchors**: `skills/ai-kit-spec-execute-superpowers/`, `skills/ai-kit-cross-ai/`, `skills/ai-kit-session-wake/`; secret-scanner copies in `skills/ai-kit-session-wake/ai_kit_session_wake/reset_parse.py`, `skills/ai-kit-spec-goal-prompt/scripts/gp_common.py`, `skills/ai-kit-spec-review/references/cross-ai.mjs` (`redactSecrets`), fourth copy unknown until research *(amended 2026-11-13, 32.3 spec: the fourth is `skills/jev-fast-decision/scripts/jev_ladder.py` (`_SECRET_RE`); a fifth, narrow one is `skills/ai-kit-commit-fold/scripts/flow_pr.py` (`_TOKEN`), and `tests/gsd_curated_eval.py` (`SECRET_RX`) is a test helper)*; new: one shared scanner (home must survive copy installs, DIST-03), evals; docs: each SKILL.md
**Success Criteria** (what must be TRUE):
  1. Each of the three skills has `evals/evals.json`, about 20 trigger queries (half near-misses) and tests that run in the unit tier. *(amended 2026-11-07, 32.1 D-01: `ai-kit-spec-execute-superpowers` keeps its evals passing; every caller the DEF-02 scanner change touches has unit-tier tests; `ai-kit-session-wake` gains new-shape evals in the phase that next materially changes its SKILL.md (JDG-03, JDG-04); `ai-kit-cross-ai` gains them in Phases 37-38)*
  2. The re-judge report shows each of the three with no critical or high finding, or grade B or better, and no regression beyond judge variation. *(amended 2026-11-07, 32 spec: this criterion is the judge bar, JDG-04)* *(amended 2026-11-07, 32.1 D-01: the loop 32.3 re-judge covers only the skills whose SKILL.md this phase adds or materially changes, as JDG-04 reads, each keeping its bar with no regression beyond judge variation; `ai-kit-cross-ai` is not brought to the bar here)*
  3. One shared secret-shape scanner with more key shapes replaces the four copies; tests show every former caller catches the new shapes, and a copy install of each caller still works. *(amended 2026-11-13, 32.3 spec: the former callers are the five shipped scanners and the curated-config eval test helper (DEF-02 amended); a copy install means each caller's folder copied as a real directory with only the sibling skills it already needs today, so session-wake is copied with `ai-kit-spec-review` (its existing reach, backlog 999.19); a guard test also fails on a drifted copy or a new key-shape list)*

**Plans**: 5/5 plans complete
- [x] 32.3-01-PLAN.md
- [x] 32.3-02-PLAN.md
- [x] 32.3-03-PLAN.md
- [x] 32.3-04-PLAN.md
- [x] 32.3-05-PLAN.md

### Phase 32.4: Batch 4, planning skills and the closing report

**Goal**: `ai-kit-spec-goal-prompt`, `ai-kit-gsd-spec-discuss` and `ai-kit-gsd-curated-config` reach the judge bar with their known fixes, and the refreshed report shows every kept skill with evals and tests. *(amended 2026-11-07, 32.1 D-01, owner batch scope "Narrow": the three skills, already at the bar (92.8 A, 84.8 B, 82.4 B), keep it with their named fixes; the closing report shows all 15 judged skills with their bar, evals and test state and names the phase that brings each deferred skill to the bar)*
**Depends on**: Phase 32.1, Phase 32.2, Phase 32.3
**Requirements**: FLOW-08, FLOW-09, JDG-03, CUR-06, DEF-03, DEF-04, DEF-06, DEF-07, DEF-08, DEF-10
*(DEF-08 was added 2026-11-07 by owner decision; DEF-10 was added 2026-11-07 at the Phase 32 close-out.)*
**Code anchors**: `skills/ai-kit-spec-goal-prompt/scripts/` (`gp_render.py`, `gp_sections.py` refusal of long lines), `skills/ai-kit-gsd-spec-discuss/` (`SKILL.md`, `scripts/decide.py` *(amended 2026-11-07, 32 spec: deleted in Phase 29 (29 D-14); spec-discuss asks `jev-fast-decision` as a black box)*), `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/cli.py` (the `review.effort.opencode` write) and `presets.py`; new: evals for the three skills, closing re-judge report; goal-prompt rails in `skills/ai-kit-spec-goal-prompt/scripts/gp_sections.py` (`rail_sections`, `stop_lines`) with `tests/test_ai_kit_spec_goal_prompt_render.py`; goal-prompt entry `goal_prompt.py` (`build_parser`) for the spec-discuss handoff; spec-discuss analyze-mode and auto-mode text in its `SKILL.md`; docs: each SKILL.md
**Success Criteria** (what must be TRUE):
  1. goal-prompt wraps long lists and commands over several lines instead of refusing them.
  2. Each of the eight spec-discuss polish items has a fix and a pinned doc-contract test, including analyze-mode trade-offs written as one header per option with pros and cons bullets and interactive questions that first say what each named item is and who uses it.
  3. curated-config no longer writes `review.effort.opencode = "high"`, and a test pins it. *(amended 2026-11-13, 32.4 spec S5: the v1 `apply-review` command's fixed write goes; the v2 planner's catalog-derived, model-paired and labelled effort row stays, since gsd-core 1.16.0 carries it as `#<variant>` on the model (CUR-06 amended))*
  4. The refreshed re-judge report shows all 15 kept skills with `evals/evals.json`, trigger queries and tests (JDG-03), each meeting the judge bar (JDG-04). *(amended 2026-11-07, owner decision: the 15 judged skills; `ai-kit-commit-fold` stays excluded as in Phase 32 criterion 1)* *(amended 2026-11-07, 32.1 D-01, owner batch scope "Narrow": the refreshed report shows all 15 judged skills, each with its bar result, its `evals/evals.json`, trigger-query and test state, and, for a skill not yet at the bar or without evals, the phase that brings it there: `ai-kit-cross-ai` Phases 37-38, `ai-kit-spec-review` Phases 39-40, `ai-kit-session-wake`'s evals the phase that next materially changes its SKILL.md; the goal-prompt, spec-discuss and curated-config SKILL.md files this phase changes keep their bar with no regression beyond judge variation)*
  5. In auto mode spec-discuss ends by preparing the autonomous-run prompt for the discussed range through goal-prompt, which stops only on a blocker; without goal-prompt it says so and stops.
  6. goal-prompt's rails say when a run may ask the owner, forbid ending a turn with a waiting message while independent work remains, and require the local time, running step and start time in every progress ping, each pinned by a doc-contract test within the prompt's length caps.
  7. spec-discuss lists the recommended run mode first with `(Recommended)`, and its text documents the one-subagent-per-phase interactive relay (questions out in batches, answers back to the same subagent); doc-contract tests pin both.
  8. Before an auto-mode run starts, spec-discuss shows the owner a short summary of every requested item in the range and how it plans to resolve each one, and waits for the owner's go-ahead; a doc-contract test pins it (DEF-08). *(added 2026-11-07, owner decision)*
  9. `tests/test_curated_config_e2e.py`'s `test_tracer_against_real_installed_gsd_tools` passes when `TMPDIR` points inside a GSD project checkout (today its fresh project then sits inside the checkout's project and apply refuses with `applied: false`): curated-config's behaviour for a new project nested inside another project is decided and tested, and the six-environment custom-tmpdir row runs in a clone that keeps `.planning/`, so it catches this case (DEF-10). *(added 2026-11-07, Phase 32 close-out)* *(amended 2026-11-13, 32.4 D-15, D-16: the custom-tmpdir row has no clone; the fresh repository holding its TMPDIR gains a synthetic `.planning/`; the fix covers curated-config's v1 and v2 write flows (DEF-10 amended))*

**Plans**: 9/9 plans complete in 4 waves *(revised 2026-11-13 per cross-AI review cycle 1: 32.4-03 waits for 32.4-02, whose rendering it documents; the judge loop moves to wave 4)*
- [x] 32.4-08-PLAN.md
- [x] 32.4-09-PLAN.md
**Wave 1**
- [x] 32.4-01-PLAN.md — goal-prompt wraps long lists and the runner command; answers accept the six owner run-rule fields (wave 1)
- [x] 32.4-04-PLAN.md — spec-discuss handoff, eight polish items, run-mode order, interactive relay, pre-run summary (wave 1)
- [x] 32.4-05-PLAN.md — curated-config nested new project (v1 and v2), apply-review drops the fixed opencode effort, env-matrix synthetic .planning (wave 1) *(closed by gap plan 32.4-08: the custom-tmpdir matrix row is identical in 2 environments; see 32.4-05-SUMMARY.md and 32.4-08-SUMMARY.md)*
- [x] 32.4-06-PLAN.md — re-judge report shows evals, trigger queries, test modules and deferred phases for all 15 skills (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 32.4-02-PLAN.md — goal-prompt FLOW-09 rails, merged lines, e2e list line, owner fields rendered, goldens regenerated, R4 caps fixture (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 32.4-03-PLAN.md — goal-prompt SKILL.md and READMEs document owner fields, caller answers, wrapping and the cross-AI limit (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 32.4-07-PLAN.md — loop 32.4 judges goal-prompt, spec-discuss and curated-config (wave 4, checkpoint)

### Phase 32.5: codebase-memory-mcp replaces codegraph (INSERTED)

**Goal**: Every live place where ai-kit indexes, checks, recommends or documents a code-exploration tool uses codebase-memory-mcp instead of codegraph, for every host (opencode and pi included); history records keep their wording.
**Depends on**: Phase 32.4
**Requirements**: IDX-01, IDX-02, IDX-03, IDX-04, IDX-05, IDX-06, IDX-07
*(inserted 2026-11-14, owner decision: "find every reference to codegraph and change it to codebase-memory-mcp"; `32.5-SPEC.md` is its scope; the owner first chose a quick task, then the same day a phase run with 33-34 through `/gsd-autonomous`; the global instruction files outside the repo were updated the same day)*
**Code anchors**: `skills/ai-kit-commit-fold/scripts/flow_index.py` (`codegraph_step` (replaced by codebase-memory-mcp in Phase 32.5), `_codegraph_status`, `_codegraph_run`, `refresh`), `flow_brief.py`, `fold.py index`; `skills/ai-kit-spec-review/ai_kit_spec/detection.py` (`run_codegraph_index`, `CODEGRAPH_INDEX_TIMEOUT_SECONDS`), `cli.py`, `tooling_guidance.py`, `reviewer_dispatch.py`, `execute_dispatch.py`; `skills/ai-kit-spec-execute-superpowers/ai_kit_spec_superpowers/dispatch_injection.py`, `cli.py`; `tools/global_rules.py`, `config_doctor_checks.py`, `config_doctor_appliers.py`, `setup.py`, `setup_dev.py`, `wizard_app.py`, `hooks/advisor_core.py`; `skills/_shared/ai_kit_rules_common/code_exploration.py`, `tool_presence.py`; new: `.cbmignore`; docs: `AGENTS.md`, `README.md`, `docs/run-book/graphify.md`, the live SKILL.md files and references
**Success Criteria** (what must be TRUE):
  1. The boundary step and `fold.py index` refresh codebase-memory-mcp and never run codegraph; the unit brief names changed functions from the new index. *(amended 2026-12-13, owner decision, FLOW-15: an optional manual boundary prepares the brief without index refresh; explicit `fold.py index` refreshes indexes. A new linked worktree's post-checkout queue runs detached; recover missing or stale indexes at query time or by explicit refresh, without blocking start, planning or the first wave. `flow_unit.py` seeds a brief only if missing in a linked checkout. This does not reopen Phase 32.5.)*
  2. Review and execute lane guidance names codebase-memory-mcp on every runtime, with the MCP tools or the CLI form.
  3. Detection, `make setup-dev`, the doctor, global rules, the advisor hook, the wizard and the project-rules code-exploration rule use codebase-memory-mcp; no live code path runs or recommends codegraph.
  4. A live-set search for codegraph (replaced by codebase-memory-mcp in Phase 32.5) finds only replacement notes; history paths are untouched; `.cbmignore` keeps `.planning/` out of the index; `make check-dogfood` and `make test` pass.
  5. graphify is unchanged and a backlog entry evaluates whether codebase-memory-mcp's document graph makes it redundant.
  6. A SKILL.md whose only change is the tool name and its commands is recorded as not materially changed (no judge loop); any other SKILL.md change meets the judge bar (JDG-04).

**Plans**: 10/10 plans complete in 5 waves *(amended 2026-11-14, owner decision: run through `/gsd-autonomous` with Phases 33 and 34 instead of a quick task; no quick plan was written)*
**Wave 1**
- [x] 32.5-10-PLAN.md — runner tripwire stub for the tool and stripped `CBM_CACHE_DIR` and `OPENCODE_CONFIG`, before any other plan's tests (wave 1)
- [x] 32.5-05-PLAN.md — live REQUIREMENTS, ROADMAP and pending-todo rows name codebase-memory-mcp; backlog 999.24 (graphify redundancy) (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 32.5-01-PLAN.md — boundary refresh (with coverage gaps), `fold.py index` and the unit brief (paged project lookup) on codebase-memory-mcp through a recording fake; commit-fold text; root `.cbmignore` (wave 2)
- [x] 32.5-02-PLAN.md — shared code-exploration rule, tool-presence key, house rule R07 and the tool advisor on codebase-memory-mcp (wave 2)
- [x] 32.5-03-PLAN.md — global-rules writer migrates a leftover installer block to the codebase-memory-mcp block; doctor row `cbm-global-block`; setup and wizard strings (wave 2)
- [x] 32.5-04-PLAN.md — read-only per-host registration reader (disabled, malformed, inferred pi, `$OPENCODE_CONFIG`) and one-call index helper; spec-config's alternative step renamed (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 32.5-06-PLAN.md — lane guidance per runtime (MCP tools or CLI form), superpowers pre-dispatch index, old probe removed (wave 3)
- [x] 32.5-07-PLAN.md — `make setup-dev` checks the binary and prints its install command; doctor binary and registration rows (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 32.5-08-PLAN.md — docs, skill text, `.gitignore`, runner template comment and dogfood re-render (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 32.5-09-PLAN.md — the phase gate: live-set check, history check, real `.cbmignore` check with a positive control, `make test`, `make check-dogfood`, then `make test-env-matrix` (wave 5)

### Phase 33: One config design

**Goal**: ai-kit keeps its settings in one neutral `config.toml` per layer (project `.aikit/config.toml` over user `~/.config/ai-kit/config.toml`), one table per concern with role-keyed lanes; `review-spec.toml`, the GSD retry block and the user `cross-ai.json` migrate on their own; ai-kit writes no key into another tool's schema and runs without `.planning/`.
**Depends on**: Phase 32.5
**Requirements**: CFG-01, CFG-02, CFG-03, CFG-04, CFG-05, CFG-06
*(rewritten 2026-11-14 from the owner's decisions; the 2026-11-13 agent draft — one file per concern, `lanes.toml`, `.aikit/cross-ai.json` — was never approved and is superseded; history: tag `archive/phase-33-agent-draft`)*
**Code anchors**: `skills/ai-kit-spec-review/ai_kit_spec/config_io.py`, `trust.py`, `cli.py`, `quota.py`; `skills/ai-kit-spec-execute-superpowers/ai_kit_spec_superpowers/dispatch_injection.py` (`cfg_resolve`, `assemble_candidates`); runner `cross-ai.mjs` (`aiKitConfigDir`, `loadOverlay`, `workflowValue`, `resolveRetry`); status-line config `tools/common_config.py`; jev consent state in `skills/jev-fast-decision/scripts/jev_review.py`; `ai_kit_spec/local_secrets.py`; new: settings inventory and decision record, migration code; docs: `skills/ai-kit-spec-config/SKILL.md`, README config section
**Success Criteria** (what must be TRUE):
  1. A recorded decision, backed by an inventory of every setting (reviewers and executors with the trust file, hooks, project rules, status line, jev consent, secrets, runner retry), chooses one file with a section per area or one file per concern, project layer over user layer.
  2. A project with an old `review-spec.toml` (local or global) is migrated on the first run with nothing lost, and every caller reads the new config.
  3. The runner reads its retry settings from ai-kit's config; a GSD `config.json` carrying a `workflow.cross_ai_retry` block is migrated once and not read again.
  4. Tests show every config write is atomic and keeps comments, formatting and unrelated entries.
  5. Every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation.
  6. `config.toml` has the tables `[models]`, `[lanes]` with `[[lanes.review]]` and `[[lanes.execute]]`, `[runner]`/`[runner.retry]`, `[jev]` and `[hooks]`; no table or file is named after a skill or host; trust covers only the command-bearing lane entries (CFG-05).
  7. A test shows no ai-kit writer puts a key outside gsd-core's key list into a GSD config, and the roster resolve, the runner's retry resolution and spec-config's check-only path work in a repository without `.planning/` (CFG-06).
  *(criteria 1 and 3 amended 2026-11-14: criterion 1's choice is made — one `config.toml` per layer; criterion 3's settings live in `[runner.retry]`, and the user `cross-ai.json` migrates too)*

**Plans**: 12/12 plans complete in 8 waves *(replanned 2026-11-14 from the rewritten SPEC and CONTEXT; the 2026-11-13 draft's plans are history under `.planning/research/2026-11-13-phase-33-agent-draft/`)*
**Wave 1**
- [x] 33-01-PLAN.md — comment-keeping TOML splicer and fsync'd atomic publish (wave 1)
- [x] 33-02-PLAN.md — runner reads `[runner.retry]` from config.toml through a TOML-subset reader (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 33-03-PLAN.md — one user-config-dir rule with a parity test; atomic status-line recovery (wave 2)
- [x] 33-04-PLAN.md — runner migrates the GSD retry block and the user cross-ai.json once (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 33-05-PLAN.md — roster migration module (purpose picks the role) and the trust digest (wave 3)
- [x] 33-06-PLAN.md — retry docs move to `[runner.retry]` with their pins (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 33-07-PLAN.md — every roster reader uses config.toml lanes by role, with migration and trust (wave 4)
- [x] 33-08-PLAN.md — fact-only config.toml renames in other skills (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 33-09-PLAN.md — render-toml writes `[lanes]` through the splicer; fixtures move (wave 5)

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 33-10-PLAN.md — spec-config text and evals for config.toml (wave 6)

**Wave 7** *(blocked on Wave 6 completion)*
- [x] 33-11-PLAN.md — decision record, scans, no-.planning runs, README section, phase gate (wave 7)

**Wave 8** *(blocked on Wave 7 completion)*
- [x] 33-12-PLAN.md — judge loop 33 for spec-config and curated-config (wave 8)

### Phase 34: jev backends by host and Laya calibration

**Goal**: jev picks its backend per host from ai-kit's config, with the home-file key strictly last, and Laya's accuracy is measured against its floor.
**Depends on**: Phase 33
**Requirements**: JEV-01, JEV-03, JEV-07, JEV-10, JEV-11, JEV-12, JEV-13
*(amended 2026-11-14 from the owner's decisions: no Laya upgrade in this phase; version-keyed capability records fetched once when unknown; TypeSafe awareness; a no-Zen, no-delegation guard)*
*(JEV-10 and JEV-11 were added and JEV-03 amended 2026-11-07 from the owner's decisions on `.planning/research/2026-11-07-jev-vs-typesafe-ai.md`.)*
**Code anchors**: `skills/jev-fast-decision/scripts/jev_review.py` (`LAYA_DEFAULT_URL`, `_laya_url`, `_backend_choice`, `_typesafe_key_sources`, `_keyed_remotes`, `probe_report`, `_laya_probe`, `_get_probe`, the capability `TABLE`); new: Laya version and fingerprint, version-keyed capability records with a fetch-once step, TypeSafe model records, `--check-updates` as on-demand refresh; the Laya server version (llm-env, outside ai-kit); `backends/laya.md`; `scripts/eval_cases.py` (`calibrate`, `_run_calibration`); the Phase 33 config reader; jev on/off knob read by `skills/ai-kit-gsd-spec-discuss/scripts/decide.py` (`find_client`, `client_ok`) and the Phase 29 shared client; docs: `skills/jev-fast-decision/SKILL.md`, `reference.md`, new: calibration how-to *(amended 2026-11-07, 32 spec: `decide.py` was deleted in Phase 29 (29 D-14); `find_client` and `client_ok` now live in `skills/jev-fast-decision/scripts/jev_ladder.py`, the shared client)* *(amended 2026-11-13, 33 D-03, D-20: the Laya URL and the jev on/off knob live in the `[jev]` section of `config.toml` (project `.aikit/config.toml` over user `${XDG_CONFIG_HOME:-~/.config}/ai-kit/config.toml`, per key), read through Phase 33's layered TOML reader, which jev-fast-decision copies with a parity test to stay self-contained; Phase 33 names the section and creates no file)*
**Success Criteria** (what must be TRUE):
  1. jev's probe shows the backend it picked on each host: Laya first at the URL from ai-kit's config (asked once on the first run when no Laya answers), TypeSafe from the environment, the home-file key fallback last; tests run in a scratch home; the probe names a missing key source and the multiplexer hint without printing a value, and the home-file fallback is removed once agent shells inherit the key (or kept with a recorded reason). *(amended 2026-11-15: at any address, with the environment variables as session overrides and host-bound consent for a Laya off loopback)*
  2. A calibration run records Laya's accuracy against its floor and the re-judged opencode judge lane, and the calibration script has a documented how-to. *(amended 2026-11-07, owner decision, JEV-03: Laya is upgraded from 0.4.2 to 0.4.27, or the reason to stay is recorded, before the run; the run records confident-answer accuracy with the Laya version and checkpoint revision)* *(amended 2026-11-14, owner decision: no upgrade step — the owner upgraded Laya in `llm-env`; the run uses the version at the configured address)*
  3. `jev-fast-decision` keeps its judge result with no regression beyond judge variation. *(amended 2026-11-07, 32 spec: criterion 6 changes jev's SKILL.md, so the full judge bar applies: every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation)*
  4. With the jev knob off every skill behaves as if jev were not installed, and the knob is asked once when absent (scratch-home tests). *(amended 2026-11-15: the knob is `[jev] enabled`; `GSD_PATH_JEV` overrides it for a session in both directions)*
  5. *(rewritten 2026-11-14, owner decision, JEV-10)* jev's probe determines the Laya version at the configured address (server field, then `[jev] laya_version`, then "not exposed" with a fingerprint of `/openapi.json` routes and `/health` revisions); when that version's capabilities are unknown it fetches Laya's published notes (PyPI, README) once with public requests and records them until the version or fingerprint changes, never turning a capability cell to verified; `--check-updates` refreshes on demand (fake-server tests).
  6. The skill text (SKILL.md's result recipe and `backends/laya.md`) states that a confident Laya answer is not proven accurate, citing the 32-case run that measured about half right when confident (JEV-03). *(added 2026-11-07)* *(amended 2026-11-15: citing the latest calibration's numbers and date; the 2026-10-23 32-case run until a new run exists)*
  7. A recorded decision keeps Laya's official MCP server outside the decision path, with the reason (it would bypass the one-item-per-call rule, size guard, thresholds, receipts and answer log), and a spike records whether several questions over one shared state answer better on TypeSafe than merged contexts (JEV-11). *(added 2026-11-07)*
  8. A new TypeSafe model id or unknown feature triggers one fetch of the official skill's doc flow and a record of what changed and which jev features it could serve (JEV-12). *(added 2026-11-14)*
  9. A guard test keeps Zen out of the skill and fails on any step that delegates Laya's or the official skill's install or upgrade to another repository (JEV-13). *(added 2026-11-14)*

**Plans**: 10/10 plans complete in 8 waves *(revised 2026-11-15 per cross-AI review cycle 2: 34-08 waits for 34-07, whose skill text its guard scans and may reword)*

Plans:
**Wave 1**
- [x] 34-01-PLAN.md — jev_config.py: parity-tested copy of the layered reader and splicer, config_set, knob, Laya URL order (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 34-02-PLAN.md — client: Laya at any configured address with host-bound consent, config set, first-run question, key order and hint (wave 2)
- [x] 34-03-PLAN.md — jev_learn.py: Laya version, fingerprint with idle reuse, version-keyed records, fetch-once notes (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 34-04-PLAN.md — the [jev] enabled knob with GSD_PATH_JEV as a session override; callers stop forcing it (wave 3)
- [x] 34-05-PLAN.md — jev_learn.py: TypeSafe model-id notes and the once-per-id doc flow (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 34-06-PLAN.md — wire learning into --probe, the answer-path model note and --check-updates (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 34-07-PLAN.md — SKILL.md, reference.md, backends and evals for settings, records, limit sentence and MCP record (wave 5)

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 34-08-PLAN.md — no-Zen no-delegation guard, design record and READMEs, REQUIREMENTS and ROADMAP amendments (wave 6)

**Wave 7** *(blocked on Wave 6 completion)*
- [x] 34-09-PLAN.md — live Laya calibration and TypeSafe shared-state spike records (orchestrator step) (wave 7)

**Wave 8** *(blocked on Wave 7 completion)*
- [x] 34-10-PLAN.md — judge loop 34 for jev-fast-decision (wave 8)

**Cross-cutting constraints:** <!-- gsd:generated -->
- SPEC R8 adjacency, empty and ordering: records only

### Phase 35: Model discovery and catalog

**Goal**: spec-config shows every model the machine can reach, with where it was listed from, whether it is usable, and catalog facts labeled by how sure they are.
*(amended 2026-11-14, owner decision: this catalog is step one of spec-config's flow — catalog every model, download models.dev and Artificial Analysis (LM Arena as the alternative), classify; Phase 36 then proposes the coding and review sets for the owner to confirm; the catalog settings live in `config.toml` `[models]`)*
*(amended 2026-11-16, 35 D-03, owner decision: Arena is merged whenever enabled in `[models]`, not only as an alternative, because Artificial Analysis needs a key and some of its properties can be incomplete)*
**Depends on**: Phase 33
**Requirements**: HUB-02, HUB-03, HUB-06, HUB-08, HUB-09
**Code anchors**: `skills/ai-kit-spec-review/ai_kit_spec/detection.py` (`detect_opencode_models`, `detect_cursor_agent_models`, `detect_codex_models`, `parse_*` listings); `model_sources.py` (`fetch_models_dev`, `fetch_artificial_analysis`); `catalog_build.py` (`build_model_catalog`); `model_catalog.py` (`merge_catalog_entry`, `split_catalog_meta`); `model_matcher.py`; `cache.py`; new: Arena source, copilot and pi listing, usability state; opencode entry of the runner's `RUNTIMES` table in `skills/ai-kit-spec-review/references/cross-ai.mjs`; `detection.py` (`parse_opencode_api_models`); attribution in `model_sources.py` (`fetch_artificial_analysis`); docs: `skills/ai-kit-spec-config/SKILL.md`
**Success Criteria** (what must be TRUE):
  1. spec-config lists providers and models from claude, opencode, pi, cursor, codex and copilot, each with where it was listed from and a separate usability state (verified with date, rejected with the error, or visibly unverified).
  2. Each model carries a tier (four or more, effort-aware), class, relative cost, modalities and strengths merged from models.dev, Artificial Analysis and the Arena leaderboard, each value labeled measured or judged, with cache times; each source's required attribution is shown, no Artificial Analysis data is committed or shipped, and Arena data comes from the official CC-BY-4.0 dataset.
  3. Removed models and providers no longer configured are flagged as stale in the output.
  4. The opencode CLI profile and the runner comments match the installed opencode's own `--help` (providers, effort levels, `opencode models` flags), and a test fails on a flag the recorded help lacks.
  5. Each model carries its context window size when a source states it, labeled measured or judged, with an unknown size shown as unknown; Phase 39's prompt-size check reads it. *(added 2026-11-16, GSD lane-handling study; amended 2026-11-16, 35 D-09, owner decision: the window is kept per (runtime, model) with its source label, a user override is per (runtime, model) in `[models]`, and the prompt-size check reads the runtime's value)*
  6. Every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation.
  7. A test fails when code, a default, a rail, a skill, a doc or a test hardcodes a provider or model name other than `router-env/<x>` (tests for pi and opencode only; the bare-id hosts use invented placeholders); the guard has a committed baseline that can only shrink, marked examples pass and decision-making lists fail. *(added 2026-11-16, owner rule, HUB-09)*
  8. A host with no non-interactive model list shows seed, web-search and herdr-extracted candidates, each labeled by how sure it is, and none of them is ever required. *(added 2026-11-16, owner decision, 35 R3)*

**Plans**: 28/28 plans complete
- [x] 35-01-PLAN.md
- [x] 35-02-PLAN.md
- [x] 35-03-PLAN.md
- [x] 35-04-PLAN.md
- [x] 35-05-PLAN.md
- [x] 35-06-PLAN.md
- [x] 35-07-PLAN.md
- [x] 35-08-PLAN.md
- [x] 35-09-PLAN.md
- [x] 35-10-PLAN.md
- [x] 35-11-PLAN.md
- [x] 35-12-PLAN.md
- [x] 35-13-PLAN.md
- [x] 35-14-PLAN.md
- [x] 35-15-PLAN.md
- [x] 35-16-PLAN.md
- [x] 35-17-PLAN.md
- [x] 35-18-PLAN.md
- [x] 35-19-PLAN.md
- [x] 35-20-PLAN.md
- [x] 35-21-PLAN.md
- [x] 35-22-PLAN.md
- [x] 35-23-PLAN.md
- [x] 35-24-PLAN.md
- [x] 35-25-PLAN.md
- [x] 35-26-PLAN.md
- [x] 35-27-PLAN.md
- [x] 35-28-PLAN.md

### Phase 36: spec-config as the hub

**Goal**: Every `ai-kit-spec-*` skill reaches its config through spec-config, and the config keeps reviewers and executors apart with opt-in escalation.
**Depends on**: Phase 35
**Requirements**: HUB-01, HUB-05, HUB-07, HUB-10 *(HUB-05 amended 2026-11-16, free-lane pool study, PROVISIONAL: a flagged lane records its pool and its fallback comes from a different pool; HUB-10 added 2026-11-16, 36 D-23, PROVISIONAL: a free model's data-use note and the owner's confirmation)*
**Code anchors**: `skills/ai-kit-spec-config/SKILL.md` and `references/`; `ai_kit_spec/config_io.py`, `model_ranker.py`; missing-config chain in `skills/ai-kit-spec-review/SKILL.md`, `skills/ai-kit-spec-execute/SKILL.md`, `skills/ai-kit-spec-execute-superpowers/SKILL.md`; new: hardcoded-referee test; effort form per runtime in `ai_kit_spec/runner_dispatch.py` (`build_runner_argv`, `runner_flags`); docs: those SKILL.md files, README *(amended 2026-11-16, 36 D-01 to D-12: also `routing.py` (the `review_only` route), `commands.py` (`SUPPORTED_EXECUTE_CLIS`, `execute_cli_error`), `cli.py` (`dispatch-execute`, `probe-quota`), `execute_selection.py`, `config_migrate.py`, `references/cross-ai-dispatch.md`; new: `config-status` and `propose-lanes` subcommands, a lane-effort and lane-escalation module, per-role orders in `config_io.py`; the referee rule goes into Phase 35's guard module; `skills/ai-kit-spec-execute/SKILL.md` is not changed, the router never reads lanes)*
**Success Criteria** (what must be TRUE):
  1. Running a spec skill on a project with no config chains spec-config; with spec-config missing it fails with a message naming the fix; `--no-cross-ai` still runs on the session model with no config. *(amended 2026-11-16, 36 D-02, D-03: "a spec skill" means the review skill and the execute adapter, through a read-only `config-status` command (`active`, `pending`, `none`); on `none` the skill asks once (run setup, run once on the session model, stop); a host that cannot ask prints the notice and continues on the session default; Phase 41 keeps the adapter's block)*
  2. The written config separates reviewers from executors, each with priorities, effort per model and runtime and model escalation flags that are off by default; an effort is passed only when the model supports it, in the runtime's own form, and never dropped silently. *(amended 2026-11-14, owner decisions, superseding the 2026-11-13 draft note: the written config is `config.toml` `[[lanes.review]]` and `[[lanes.execute]]` (project `.aikit/config.toml` over the user file, trust covering command-bearing lanes, `config-trust/`); executor lanes and escalation flags go there through Phase 33's splicing writer)* *(amended 2026-11-16, 36 D-04 to D-06: the order of each role is `[lanes.policy.<role>] ladder`; the effort forms for codex, pi, cursor and opencode land here, claude's `--effort` and copilot's `--reasoning-effort` have no runner path until Phase 37, so the wizard does not ask for them and a hand-written one prints `ignored` with its reason; the flags are stored and read through one function and no run reads them before Phases 37, 40 and 41)*
  3. jev ranks the candidates (flagship-class models for review and coding-class models for execution by default) and the owner picks *(amended 2026-11-14, owner decision: spec-config first catalogs every reachable model (Phase 35), classifies it, then proposes a coding set and a review set separately for the owner to confirm; nothing is labelled review by default)*; a test fails when a skill, rail or default hardcodes a referee name *(amended 2026-11-16, 35 D-16 to D-18, owner rule: this is the same guard family as Phase 35's hardcoding guard, which fails on any provider or model name other than `router-env/<x>`; this phase extends that guard, it adds no second mechanism)* *(amended 2026-11-16, 36 D-07, D-09: a read-only `propose-lanes --purpose review|execute` prints the ranked shortlist (5 by default), jev scores each candidate from labelled facts and the deterministic scorer stands in when jev gives no answer, `router-env/<x>` aliases are listed apart as assumed, and the referee rule fails an unmarked lane alias in a skill, rail, default or doc)*.
  4. Each role has its own priority order (`[lanes.policy.review]` and `[lanes.policy.execute]`), only the chosen lanes are written, an effort is offered only from known levels or after one accepted test call and is never dropped silently, and an escalation flag is written only on an explicit yes. *(added 2026-11-16, 36 D-04 to D-06, owner observations items 3 and 4 and the 2026-10-29 lane todo)*
  5. No lane is refused because of a runtime-table flag: `review_only` no longer refuses in routing, execute selection or `dispatch-execute`, and a missing runner formula refuses with its own named reason. *(added 2026-11-16, 36 D-08, owner directive that a table never decides)*
  6. After a verified migration the old roster file is deleted unless the owner keeps a backup, and spec-config run with no way to ask prints its pending decisions and writes nothing. *(added 2026-11-16, 36 D-10, D-11, owner observation items 5 and the headless note; the backup default needs owner confirmation)*
  7. Every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation. *(amended 2026-11-20, 36 plan time: the SKILL.md files this phase changes materially are `ai-kit-spec-config`, `ai-kit-spec-review` and `ai-kit-spec-execute-superpowers`, all three judged in loop 36; `ai-kit-spec-review`, below the bar at the Phase 32 baseline (75.2 C) and deferred to Phases 39-40, reaches the bar in this phase, the first that changes its SKILL.md since, with its Markdown scenarios converted to new-shape evals)*
  8. A zero-price model can be selected in spec-config (its own group in the proposal, with its price source), the owner's yes writes a `usage_limited` flag on the lane and nothing else does, a role holding only usage-limited lanes gets an alternative proposed or an explicit-none warning, and the wizard's questions and written file are identical with and without herdr. *(added 2026-11-16, re-run 2, 36 D-15 to D-19, owner directive on free models and herdr hosting)* *(amended 2026-11-16, free-lane pool study, 36 D-20 to D-22, PROVISIONAL, needs owner confirmation: the flag is written with the lane's pool (provider plus free tier); a flagged lane's fallback is the first lane of the role that is neither flagged nor in the same pool; the wizard warns that other free models of the same provider share one pool. Source: `.planning/research/2026-11-16-opencode-free-models.md`, where the shared pool is reported by users and not confirmed by a maintainer)*
  9. When the owner selects a free model that is not known to be local, the wizard shows its data-use note (`zero_retention`, `may_be_kept_or_trained` or `unknown`, with source, read date and a verified or reported label, unknown never defaulted to a safe value) and asks the owner to confirm sending project content to that lane; a yes records the note and the confirmation beside the lane, a no or a skip writes no lane. *(added 2026-11-16, free-lane pool study, 36 D-23, HUB-10, PROVISIONAL, needs owner confirmation: the decline path and the closed value list; the research note finds only four listed free models zero-retention, so project code may reach a third party)*

**Plans**: 29/29 plans complete in 11 waves *(planned 2026-11-20; plan 36-29 is an orchestrator action: the judge loop for the three skills)*
**Wave 1**
- [x] 36-01-PLAN.md (wave 1): stub every new test module and regenerate the test listing
- [x] 36-02-PLAN.md (wave 1): planning amendments (R13, pool and data-use decisions D-20 to D-23, grok exclusion, review skill joins the judge bar)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 36-03-PLAN.md (wave 2): `config-status` command with the optional `--role`
- [x] 36-04-PLAN.md (wave 2): per-role orders, reader side
- [x] 36-05-PLAN.md (wave 2): effort forms, offered levels and write-time validation (`lane_effort.py`)
- [x] 36-06-PLAN.md (wave 2): proposal pool and groups (`lane_pool.py`)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 36-07-PLAN.md (wave 3): price, pool key and data-use record (`lane_price.py`, `lane_data_use.py`)
- [x] 36-08-PLAN.md (wave 3): runner exec-formula mirror, advice text and drift test
- [x] 36-09-PLAN.md (wave 3): proposal order, jev scores with the stability rule (`lane_order.py`)
- [x] 36-10-PLAN.md (wave 3): migration deletes the old roster by default, `--keep-backup`, role-correct review routing

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 36-11-PLAN.md (wave 4): lane settings validators and the writer-only free-lane check (`lane_settings.py`)
- [x] 36-12-PLAN.md (wave 4): route `no_formula` replaces `review_only`

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 36-13-PLAN.md (wave 5): `propose-lanes` command
- [x] 36-14-PLAN.md (wave 5): execute selection, save message and no-seed-refusal test
- [x] 36-15-PLAN.md (wave 5): referee rule in the hardcoding guard
- [x] 36-16-PLAN.md (wave 5): review skill no-config chain

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 36-17-PLAN.md (wave 6): lane readers (`lane_escalation`, `lane_usage_limit`, `lane_fallback`) and fallback warning
- [x] 36-18-PLAN.md (wave 6): effort form wired into dispatch, probe and previews
- [x] 36-19-PLAN.md (wave 6): execute adapter no-config chain

**Wave 7** *(blocked on Wave 6 completion)*
- [x] 36-20-PLAN.md (wave 7): per-role orders, writer side
- [x] 36-21-PLAN.md (wave 7): effort probe, `check-reviewer --effort`, write-time effort refusal

**Wave 8** *(blocked on Wave 7 completion)*
- [x] 36-22-PLAN.md (wave 8): `probe-quota --role`
- [x] 36-23-PLAN.md (wave 8): wizard JSON example test and herdr identity test
- [x] 36-24-PLAN.md (wave 8): wizard question flow and free-lane references

**Wave 9** *(blocked on Wave 8 completion)*
- [x] 36-25-PLAN.md (wave 9): spec-config SKILL.md skeleton, headless stop, config-file reference

**Wave 10** *(blocked on Wave 9 completion)*
- [x] 36-26-PLAN.md (wave 10): spec-config evals
- [x] 36-27-PLAN.md (wave 10): review and adapter evals
- [x] 36-28-PLAN.md (wave 10): README, design record, AGENTS.md wording and the `review_only` scan

**Wave 11** *(blocked on Wave 10 completion)*
- [x] 36-29-PLAN.md (wave 11): judge loop for the three skills (orchestrator action)

**Cross-cutting constraints:** <!-- gsd:generated -->
- SPEC R2 empty edge: an empty or unrecognised answer to the ask means `stop`; there is no default yes

### Phase 37: Shared runner options and session ids

**Goal**: One runner serves open-gsd cross-AI and ai-kit review and execute, with settings per call and sessions a lane can resume.
**Depends on**: Phase 36
**Requirements**: RUN-01, RUN-02, RUN-06, RUN-12 *(RUN-12 added 2026-11-16, re-run 2, 37 D-22, owner directive "herdr hosting")*
**Code anchors**: `skills/ai-kit-spec-review/references/cross-ai.mjs` (`parseArgs`, `runCli`, `runOnce`, `sameSessionArgv`, `newSessionArgv`); `ai_kit_spec/runner_dispatch.py`; render path `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/cross_ai_script.py`, `cross_ai_build.py`; rendered copy `.planning/scripts/cross-ai.mjs`; new: template-vs-copy sync test; docs: `skills/ai-kit-cross-ai/SKILL.md`, `skills/ai-kit-spec-review/references/cross-ai-dispatch.md`, `skills/ai-kit-gsd-curated-config/references/runner.md` *(amended 2026-11-16, 37 D-01 to D-18: also `ai_kit_spec/commands.py` (the effort composers go), `routing.py`, `detection.py` (the runtimes snapshot holds the runner's `--describe` fact), `cli.py` (`build-model-id`), `tools/check_dogfood.py`, `tests/cross_ai_selftest.py`; new in the template: `--describe`, `--argv-file`, the settings planner and report, the status line group, new self-test cases)*
**Success Criteria** (what must be TRUE):
  1. A runner call names runtime, provider and model, effort, escalation flags and the role (review or execute), taken from the config or from the calling skill's decision, and GSD cross-AI and ai-kit lanes both use it. *(amended 2026-11-16, 36 D-05, D-06, D-08: this phase takes over claude's `--effort` and copilot's `--reasoning-effort` (the runner has no path for either), the levels a host lists that the runner's closed sets reject (codex lists `max` and `ultra`, the runner stops at `xhigh`), the escalation flags (read through `lane_escalation`), removing the `no_formula` route and the `exec_formula` mirror field with its drift test once the runner learns each formula, and `unknown_runtime` and `no_inventory` routing)* *(amended 2026-11-16, 37 D-01, D-02, D-04, D-07, D-08: the vocabulary is `--role`, `--effort`, `--context`, `--escalate-runtime`, `--escalate-model`, `--session-id` (the provider is the id prefix, reported as a setting); the runner composes every runtime's effort form so the Python composers and the closed level sets are removed; escalation flags are carried and reported, never acted on)*
  2. A call accepts a session id and prints the one it used, and a second round with that id resumes the session (shown with a fake CLI). *(amended 2026-11-16, 37 D-03, D-12: one `--session-id` flag; the status line gains `session=<id|->`; each runtime row says whether its host takes a chosen id or mints one; a rejected id fails visibly and a role with no resume form starts fresh and reports `mode_forbids`)*
  3. A test fails when the rendered project copy drifts from the runner template. *(amended 2026-11-16, 37 D-18: the test renders the template into a scratch project and compares bytes outside the config block and the dry-run output of a call matrix, because no test may read `.planning/`; `tools/check_dogfood.py` stays the live-copy check)*
  4. Every setting a call names (model, effort, context size) is printed as applied or ignored with the reason: a fake CLI that takes no model flag or no effort is never fed one and the run says so; a runtime table is seed data and examples only, each row labeled with its source, and never decides: what a runtime accepts is learned live (its own `--help` or listing, a probe, the catalog) and live evidence beats a row; a runtime missing from the table, and a custom command lane, can still serve review or execute with each setting shown as unknown until learned, and a table row never blocks a lane. *(added 2026-11-16, GSD lane-handling study; reworded the same day after the owner's correction that ai-kit has two such tables)*
  5. A runtime the runner has no formula for runs from a declared argv file and is otherwise refused for a named fact; a model id of an unusual shape passes with an advisory behind a universal safety floor; claude runs execute through a formula labeled unverified until a live probe. *(added 2026-11-16, 37 D-05, D-06, D-09, owner directive that a table never decides and Phase 36's handoff)*
  6. The runner's own `--describe` output, recorded at detection and keyed by the template hash, replaces the Python mirrors: `exec_formula`, its drift test, the per-runtime id grammar copy, `unknown_runtime` and `no_inventory` are gone from routing. *(added 2026-11-16, 37 D-10, Phase 36 handoff)*
  7. Every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation. *(amended 2026-11-07, 32.1 D-01: `ai-kit-cross-ai`, below the bar at the Phase 32 baseline (76.8 C), was deferred here from batch 32.3; it reaches the bar, with new-shape evals and tests, in whichever of Phases 37-38 first changes its SKILL.md, and no later than Phase 38's close)*
  8. Where herdr is available a lane runs in a tab the runner opens and closes, with the same argv, settings report, session id, status line and exit code as the headless run; without herdr, with `--host none` or with `AIKIT_HOST=none` the headless path is unchanged and tested; the runner touches only the tab it opened and reads its lane's own files, never herdr's screen text or agent status, as the result. *(added 2026-11-16, re-run 2, 37 D-22 to D-29, owner directive "herdr hosting": a second transport next to the direct spawn, `--host auto|none` default none with the builders emitting `auto`, a 0700 run directory with a 0600 env file, `tab create`, `pane run` and `tab close` only; interactive agent TUIs, TUI apps, e2e runs and pane reuse stay with Phase 42 and the calling skills)*
  9. A skill a call names reaches a review or execute lane by name, by path or as inlined prose, in the first form its host has verified, and an MCP server a call names reaches the lane only through the host's per-invocation form; each host's forms carry a source label from its own help, every skill and server is printed as applied or ignored with the reason, no server value is printed and no host config is edited. *(added 2026-11-21, plan time, 37 D-31 to D-34, owner requests of 2026-11-19: `--skill-path`, `--skill-name` and `--mcp-config <run-scoped file>`; verified 2026-11-21: pi `--skill`, claude `--mcp-config` with `--strict-mcp-config`, copilot `--additional-mcp-config`; every other form unverified or unknown and not fed; which skills and servers a lane gets stays Phase 39's; grok is not a target, owner directive 2026-11-20)*

**Plans**: 26/26 plans complete in 19 waves *(planned 2026-11-21; 37-01, the live spike, and 37-24, the judge loop with the final `make test`, are orchestrator actions; plans of one wave run one after another in the one checkout)*
**Wave 1**
- [x] 37-01-PLAN.md (wave 1): live spike (D-17), help capture refresh and `37-SPIKE.md` (orchestrator action)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 37-02-PLAN.md (wave 2): recorded help fixtures for six hosts, the command-aware flag test, every new test module as a stub
- [x] 37-03-PLAN.md (wave 2): parse the whole call vocabulary and the strict call-file readers

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 37-04-PLAN.md (wave 3): settings planner v1 (reasons, names, effort forms, report lines, `model-id`)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 37-05-PLAN.md (wave 4): settings planner v2 (context forms with `bad_value`, session forms)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 37-06-PLAN.md (wave 5): planner wired into real runs, the status-line group, escalation reported

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 37-07-PLAN.md (wave 6): session ids at run time

**Wave 7** *(blocked on Wave 6 completion)*
- [x] 37-08-PLAN.md (wave 7): table gates become facts (model-id floor, named refusal, any runtime name)

**Wave 8** *(blocked on Wave 7 completion)*
- [x] 37-09-PLAN.md (wave 8): `--argv-file` lane

**Wave 9** *(blocked on Wave 8 completion)*
- [x] 37-10-PLAN.md (wave 9): claude execute and resume formulas, labeled unverified
- [x] 37-11-PLAN.md (wave 9): template-versus-render sync test

**Wave 10** *(blocked on Wave 9 completion)*
- [x] 37-12-PLAN.md (wave 10): Python call vocabulary, builder parity, template version 9

**Wave 11** *(blocked on Wave 10 completion)*
- [x] 37-13-PLAN.md (wave 11): lane skills by name, path or inlined prose
- [x] 37-14-PLAN.md (wave 11): Python effort composers removed; previews read the runner

**Wave 12** *(blocked on Wave 11 completion)*
- [x] 37-15-PLAN.md (wave 12): lane MCP servers through `--mcp-config`
- [x] 37-16-PLAN.md (wave 12): Python model-id grammar mirror removed

**Wave 13** *(blocked on Wave 12 completion)*
- [x] 37-17-PLAN.md (wave 13): `--describe` and its golden file
- [x] 37-26-PLAN.md (wave 13): curated-config closed effort set removed; a level is a token on any runner

**Wave 14** *(blocked on Wave 13 completion)*
- [x] 37-18-PLAN.md (wave 14): runner facts in the runtimes snapshot; routing reads them; `exec_formula` mirror removed
- [x] 37-19-PLAN.md (wave 14): herdr launcher, run directory and `run.json`, arch rule

**Wave 15** *(blocked on Wave 14 completion)*
- [x] 37-20-PLAN.md (wave 15): hosted transport over `runChild`

**Wave 16** *(blocked on Wave 15 completion)*
- [x] 37-21-PLAN.md (wave 16): `ai-kit-cross-ai` SKILL.md, launch-and-wait samples, three-way reason lock
- [x] 37-25-PLAN.md (wave 16): hosted-lane failure-path cases

**Wave 17** *(blocked on Wave 16 completion)*
- [x] 37-22-PLAN.md (wave 17): dispatch and runner docs, READMEs, hardcoding baseline shrink

**Wave 18** *(blocked on Wave 17 completion)*
- [x] 37-23-PLAN.md (wave 18): live copy re-render, `make check-dogfood`, shard time re-record, grok scan

**Wave 19** *(blocked on Wave 18 completion)*
- [x] 37-24-PLAN.md (wave 19): judge loop and the final `make test` gate (orchestrator action)

### Phase 38: Runner hardening and run safety

**Goal**: A hung lane no longer burns the whole window, the Phase 25 review cleanup lands, and an execute run neither starts on a checkout another run holds nor counts as done when its commits do not match its plan.
**Depends on**: Phase 37
**Requirements**: RUN-03, RUN-04, RUN-07, RUN-08, RUN-13 *(RUN-13 added 2026-11-16, re-run 2, 38 D-25 to D-33, owner directive "herdr hosting")*
**Code anchors**: `skills/ai-kit-spec-review/references/cross-ai.mjs` (new idle watchdog; dead `runCli` state, live-detection plumbing and clamp helpers to remove; tree-state helpers `treeState`, `stateSig`, `evidenceOf`, `gitFailStatus` to build the baseline on; self-test harness moved to a new sibling file); router rule in `ai_kit_spec/model_heuristics.py` (`infer_is_router`, `infer_fallback_quota`) and curated-config's router check; quota-cycle class in `ai_kit_spec_superpowers/dispatch_injection.py` (`classify_dispatch_failure`); curated-config `plan_io.py` (its skill-block code, to call gsd-core's `buildAgentSkillsBlock`); timeout restore in curated-config cleanup (symbol unknown until research); new: run lock and start-of-run baseline record, planned-tasks-versus-commits coverage check; docs: `skills/ai-kit-cross-ai/SKILL.md`, runner.md *(amended 2026-11-16, 38 D-01 to D-24: also `runChild`/`runOnce`/`runCli`, `finish`, `STATUS_TABLE`, `cycleFilePath`/`taskDigest`, `promptFiles`/`changedPaths` in the runner; the harness moves to `skills/ai-kit-spec-review/references/cross-ai-selftest.mjs`; `ai_kit_spec/error_classifier.py` (`STATUS_TO_REASON`), `runner_dispatch.py` (`resolve_route`, the redundant `return argv`), `model_heuristics.py` (the one router function), `cli.py` (`classify-dispatch-failure`), `skills/ai-kit-spec-execute-superpowers/references/dispatch-external-cli.md`, curated-config `plan_io.py`, `skills.py`, `catalog_adapter.py`, `cross_ai.py`, `cross_ai_script.py`; `tests/cross_ai_selftest.py`; new: planner and check functions in the template, lock and baseline records under the state directory)*
**Success Criteria** (what must be TRUE):
  1. With the opt-in watchdog on, a fake lane that stops printing has its process group ended after the set idle time, with an exit from the existing vocabulary; the default does not trip on a slow, quiet fake model, and the runner self-test has a case for it. For an execute lane the idle clock also resets when the checkout's tree state or commits change: a fake lane that prints nothing but keeps committing is not ended, and one that prints but changes nothing is reported. *(amended 2026-11-16, GSD lane-handling study)* *(amended 2026-11-16, 38 D-01 to D-05: the opt-in is `--idle-timeout <seconds|default>` or the baked `CONFIG.idleTimeoutS`; `default` is 900 s, labeled judged; an idle kill is a timed-out attempt that enters the existing retry ladder; execute lanes read the checkout's tree state at most once per check interval and a lane that prints but changes nothing is reported, never ended; review lanes reset on output only)*
  2. The Phase 25 cleanup is visible: one confirmed-router rule, a quota-cycle class, rendered runner copies without the long self-test, the user's lower timeout restored on cleanup, curated-config's `plan_io.py` calling gsd-core's `buildAgentSkillsBlock`, and the dead `runCli` state, live-detection plumbing and clamp helpers gone. *(amended 2026-11-16, 38 D-17 to D-21, live-verified: the router rule is one function that counts an owner statement or an alias assumed by Phase 35's naming rule; the quota class is `quota_cycle` printed with its tokens; the harness is a sibling file the render does not carry; the lower-timeout restore has no code left to restore from (its skill was removed in Phase 31, d1f0f9f), so the criterion is a visible, tested before and after in the curated-config plan entry; only three items are dead (the unused `watchChunk` parameters, the redundant `STATE_DELETE ||` term, the redundant assignment before `return argv`), while `clampCapS` and `clampAttemptTimeout` are live and stay)*
  3. An execute run records a start-of-run tree baseline and takes a run lock: two runs started at once on the same checkout leave one running and the other refused with a clear message, and a stale lock from a dead process is reported and cleared. *(amended 2026-11-16, 38 D-06 to D-10: the lock is a record under the runner's state directory keyed by the checkout root; the refused run ends with the new status `locked` and a bare exit 75; a dead runner whose child group still lives is never cleared; the baseline is reused by a later round for the same task until it ends ok)*
  4. A fake execute lane whose commits miss a planned task, that exits early, whose summary admits skipped work, or whose diff touches a forbidden file is reported as partial or failed, never done. *(amended 2026-11-16, 38 D-11 to D-15: the check is runner code over the prompt's task blocks; `partial` (new, exit 1) for an uncovered task, no commit or an admission phrase, `contract_violation` for a forbidden path, each with a printed finding from a closed list; the status line gains `coverage=` and `findings=`; a prompt with no task blocks gives `coverage=n/a`)*
  5. A run leaves no `cross-ai-*` or `xai-idx-*` entry in its temp folder after an ok, a failure, a timeout and a signal exit, shown by one self-test case. *(added 2026-11-16, 38 D-22: backlog 999.21; the code was already fixed in c535683, the proof was missing)*
  6. Every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation. *(amended 2026-11-07, 32.1 D-01: `ai-kit-cross-ai` reaches the bar with new-shape evals and tests by this phase's close if Phase 37 did not bring it there)*
  7. A runner killed hard in the middle of a lane the runner hosts in a herdr tab leaves nothing that the next run or `--sweep` cannot clean: the secret files go at once, the recorded tab is closed by id only when its id and label match the record of a dead run, no other tab is touched, an unreachable herdr keeps only a secret-free record, and the lock, the idle clock and the execute checks behave for a hosted lane as for a headless one. *(added 2026-11-16, re-run 2, 38 D-25 to D-33, owner directive "herdr hosting": a `run.json` record per run directory, a sweep at the start of every real run and on demand with `--sweep`, the lane's launcher group as the lock's child group, the idle clock reading the lane's `out` and `err` files, an output bound by truncation, the launcher deleting the env and prompt files as its first steps, and the snapshot excluding a state home that lies inside the checkout; herdr's screen text, agent status and wait output, and the existence of a tab, are still never a verdict or a liveness signal)*

**Plans**: 27/27 plans complete in 21 waves *(planned 2026-11-21; 38-01, the spike, and 38-26, the judge loop with the live sweep check and the final `make test`, are orchestrator actions; runner plans run one after another; the live runner copy is re-rendered only by 38-25)*
**Wave 1**
- [x] 38-01-PLAN.md (wave 1): spike: host output timing and pid start-time reads, `38-SPIKE.md` (orchestrator action)
- [x] 38-02-PLAN.md (wave 1): runner dead code (`watchChunk`, `dropState`), kept-helpers comment, `temp-dirs-gone` case
- [x] 38-03-PLAN.md (wave 1): curated-config timeout entry shows current and new value; doc scan test
- [x] 38-04-PLAN.md (wave 1): one confirmed-router rule in `model_heuristics.py`; `build_runner_argv` one-liner
- [x] 38-05-PLAN.md (wave 1): `quota_cycle` class, JSON `classify-dispatch-failure`, `locked`/`partial` as `real_error`

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 38-06-PLAN.md (wave 2): curated-config skipped-skill check asks gsd-core after destination binding
- [x] 38-07-PLAN.md (wave 2): runner hardcoding-baseline hits rewritten, runner entry removed

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 38-08-PLAN.md (wave 3): self-test harness moved to `cross-ai-selftest.mjs`, export list, refusal in rendered copies
- [x] 38-27-PLAN.md (wave 3): re-implemented skill-resolution helpers deleted, plan-edit tests migrated

**Waves 4 to 21** *(one plan each, in order)*
- [x] 38-09-PLAN.md (wave 4): tests of the move (export-list arch rule, rendered-copy refusal)
- [x] 38-10-PLAN.md (wave 5): `--idle-timeout`, `CONFIG.idleTimeoutS`, `planIdle`, `--print-argv` idle line
- [x] 38-11-PLAN.md (wave 6): headless idle hook, `rule=idle-watchdog`, ladder unchanged
- [x] 38-12-PLAN.md (wave 7): finding plumbing and the `coverage= findings=` status-line group
- [x] 38-13-PLAN.md (wave 8): run lock and `locked`
- [x] 38-14-PLAN.md (wave 9): stale-lock and refusal rules
- [x] 38-15-PLAN.md (wave 10): start-of-run baseline and `--baseline`
- [x] 38-16-PLAN.md (wave 11): execute tree polling and `no_tree_change`
- [x] 38-17-PLAN.md (wave 12): pure plan checks, seed lists, `--forbid`, `--plan-id`
- [x] 38-18-PLAN.md (wave 13): execute checks wired, `partial`, fail-closed git evidence
- [x] 38-19-PLAN.md (wave 14): `tab list`, hosted idle hook, output bound
- [x] 38-20-PLAN.md (wave 15): the sweep and `--sweep`
- [x] 38-21-PLAN.md (wave 16): state-home exclusion, hosted lock record, hosted equals headless for findings
- [x] 38-22-PLAN.md (wave 17): `--describe` statuses, findings and supervision flags
- [x] 38-23-PLAN.md (wave 18): `ai-kit-cross-ai` SKILL.md and doc-contract test
- [x] 38-24-PLAN.md (wave 19): dispatch doc, `runner.md`, READMEs, curated-config SKILL.md passages
- [x] 38-25-PLAN.md (wave 20): template 10, live copy re-render, shard times re-recorded
- [x] 38-26-PLAN.md (wave 21): judge loop, live sweep check, final `make test` (orchestrator action)

### Phase 38.1: Runner error classification and retry policy (INSERTED)

**Goal**: Every real-run failure the runner sees gets the right class from either output channel, and the retry policy the owner chose sets the runner's defaults.
**Depends on**: Phase 38 (quota-cycle class), Phase 33 (retry settings in ai-kit's config)
**Requirements**: RUN-05, RUN-09, RUN-10, RUN-11, RUN-14 *(RUN-14 added 2026-11-16, free-lane pool study, PROVISIONAL)*
**Code anchors**: `skills/ai-kit-spec-review/references/cross-ai.mjs` (`classifyOne`, `routeOf`, `resolveRetry`, `ladderNext`, `hardWaitFor`, and the Claude usage-limit matcher's stream handling); `references/cross-ai-errors.json`, `ai_kit_spec/cross_ai_catalog.py`, `error_classifier.py`; rendered copy `.planning/scripts/cross-ai.mjs` through the Phase 37 sync test; new: retry-policy decision record, captured router cooldown log fixture; docs: `skills/ai-kit-cross-ai/SKILL.md`, `skills/ai-kit-gsd-curated-config/references/runner.md` *(amended 2026-11-16, 38.1 D-01 to D-21: also `cross-ai-errors.json` rows and `tests/fixtures/cross_ai_errors/`, `ROW_CLASSES`, `STATUS_TABLE`, `validateRow` (the new input value `stdout`), `extractEvents` (claude's status fields), `RETRY_KEYS` and `validateRetryKey` (the new key `hard_every_s`), `ai_kit_spec/error_classifier.py` (`STATUS_TO_REASON`), `references/subprocess-quota-policy.md`, `cross-ai-dispatch.md`, ai-kit's config documentation for `[runner.retry]`; new: `38.1-RETRY-POLICY.md`, the class lock test)*
**Success Criteria** (what must be TRUE):
  1. The error catalogue classifies the listed real-run bodies (provider not configured, policy budget 429, data inspection 400, context length 400, a plan-not-open code, 502/503 capacity, copilot's "model not available") and promotes the rows that now have evidence; the model-cooldown class is set from its observed durations (2 minutes to over 2 hours). *(amended 2026-11-16, 38.1 D-01 to D-06: the failure classes are one closed list with a locking test and a new class `bad_request`; four hosts' own model-missing wording, captured live, is added per host and labeled verified, the listed bodies without a captured body are labeled unverified; the cooldown durations seen in the router's log are 24 of 34 under 2 minutes and 8 over 4 hours)*
  2. A usage-limit message printed on stdout gets the same quota class as one printed on stderr; a test covers both channels. *(amended 2026-11-16, 38.1 D-07, D-08: claude's JSON result on stdout was already classed; plain-text stdout is read through rows that opt in, after a failed attempt only)*
  3. The router's cooldown wording is classified as a quota cycle with its reset time from a captured log line, or a recorded owner decision says why not. *(amended 2026-11-16, 38.1 D-09: classed `quota` on confirmed router lanes with the reset as a display field, labeled unverified because the wording is from the router's log, not a client body)*
  4. A recorded owner decision sets the retry policy (soft retries for transient faults, periodic retries for 5xx and quota errors with early-reset checks, the 10-minute and 4-hour ladder against the shipped single wait); the runner's defaults in ai-kit's config follow it, with a test per policy branch. *(amended 2026-11-14, owner decisions, superseding the 2026-11-13 draft note: ai-kit's retry config is `config.toml` `[runner.retry]`, project over user, then the rendered `CONFIG.retry`, then `RETRY_DEFAULTS`; never a key in GSD's `config.json`)* *(amended 2026-11-16, 38.1 D-10 to D-12, owner decision: "the shipped single wait" is stale, the shipped ladder is five soft retries, one session reset, then 600, 900 and 1800 s and a stop after 55 minutes; the decision is a short first check, then every 10 minutes up to the 4-hour cap, plus one extra check just after a stated reset time inside the cap; "quota errors" means confirmed router lanes only, a direct lane's quota error stops at once as decided on 2026-11-02; recorded in `38.1-RETRY-POLICY.md`)*
  5. Every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation.
  6. A quota stop of a usage-limited lane (a free pool's `provider.free-limit` or a lane the caller names) writes a secret-free "blocked until" record in the runner's state directory, keyed by the lane's pool (provider plus tier) so lanes sharing a pool block together: now plus the stated `retryAfterMs` plus the 120 s margin of D-11 when stated, else now plus 24 hours, and a floor of 24 hours from the second consecutive failure after that time; a read-only query prints the record; `FreeTierError` is never retried and writes no record; a removed free model is `bad_model`, terminal, with no record; the captured free-limit event is a fixture. *(added 2026-11-16, 38.1 D-23 to D-27, free-lane pool study, PROVISIONAL, needs owner confirmation: the 24-hour floor against the stated reset, the second-failure rule, and the margin; source `.planning/research/2026-11-16-opencode-free-models.md`)*

**Plans**: 14/14 plans complete in 14 waves *(planned 2026-11-22; runner plans run one after another; the live runner copy is re-rendered only by 38.1-12; 38.1-13, the judge loop, and 38.1-14, the closing gate with the final `make test`, are orchestrator actions; criterion 6 (RUN-14) is carried from unit 39's commit 0b925b7)*

Plans:
- [x] 38.1-01-PLAN.md (wave 1): class `bad_request` (exit 69), `--describe` `classes`, Python map and status drift test
- [x] 38.1-02-PLAN.md (wave 2): catalogue rows for the listed real-run bodies, four promotions, narrowness and order checks
- [x] 38.1-03-PLAN.md (wave 3): host-scoped model-missing rows, recorded fixtures in `tests/fixtures/cross_ai_errors/`, evidence demotion rule
- [x] 38.1-04-PLAN.md (wave 4): plain stdout as a source for a failed attempt (`input: stdout`), claude's error fields
- [x] 38.1-05-PLAN.md (wave 5): router-scoped cooldown rows as `quota`, `reset_after_s`, `reset_seconds`
- [x] 38.1-06-PLAN.md (wave 6): retry defaults `[60, 300]`, `hard_every_s` periodic checks to the cap, in-call short waits
- [x] 38.1-07-PLAN.md (wave 7): one extra check after a stated reset, `check=` on the report line
- [x] 38.1-08-PLAN.md (wave 8): blocked-until record per pool, `--pool`, `retryAfterMs`
- [x] 38.1-09-PLAN.md (wave 9): `--blocked-status`, `--blocked-clear`, client-rule rows as `bad_request`
- [x] 38.1-10-PLAN.md (wave 10): `ai-kit-cross-ai` SKILL.md text and the class lock test
- [x] 38.1-11-PLAN.md (wave 11): quota policy, dispatch and runner docs, README, retry-policy branch map
- [x] 38.1-12-PLAN.md (wave 12): template 10 to 11, live copy re-rendered, shard times re-recorded
- [x] 38.1-13-PLAN.md (wave 13): judge loop for `ai-kit-cross-ai` (orchestrator action)
- [x] 38.1-14-PLAN.md (wave 14): closing gate: dated-note check, scans, `make test` (orchestrator action)

### Phase 39: Lane capability blocks and lens skills

**Goal**: Every review or execute lane is told exactly the tools and skills it can use, and lens skills present on the machine reach reviewers.
**Depends on**: Phase 37
**Requirements**: REV-03, REV-04, REV-05
**Code anchors**: `ai_kit_spec/reviewer_dispatch.py` (`_reviewer_full_prompt`, `dispatch_reviewer`), `tooling_guidance.py` (`build_tooling_guidance`), `execute_dispatch.py` (`build_execute_guidance`), `runner_dispatch.py` (final argv); skill scan in curated-config `skill_scan.py`; new: role-keyed per-host skill table (home decided 2026-11-16, 39 D-07, D-08: a new module of the review skill's package plus a seed data file in `references/`, loaded by curated-config through `gsd_catalog.load_ai_kit_spec_module`), capability block builder, prompt guard (size check and embedded-value validator), runner capabilities line and `--skill-path` setting; new: optional config-time jev role classifier for unknown skills; docs: `skills/ai-kit-spec-review/references/tooling-guidance.md`, `reviewer-prompts.md`, `SKILL.md`
**Success Criteria** (what must be TRUE):
  1. One role-keyed table of the skills (and MCP servers where a host allows it) present on each host is rescanned every run and read by review, execute and curated-config; an optional config-time jev step sorts an unknown skill into a role, and the owner confirms each sort.
  2. Each lane's prompt carries a capability block built from its final argv (read-only or write, shell or not, the tools found on the child's PATH, codebase-memory-mcp only when its binary is on that PATH (it replaced codegraph in Phase 32.5)); a lane without a shell is told about no shell tool.
  3. Lens skills present in the environment (the ponytail family, reducing-entropy, naming-analyzer, simplify, impeccable for UI) reach reviewers by path, and file-editing lenses run as a pass after approval; a lens is inlined where the lane cannot load it by path (Claude built-ins, pi through an allow-listed `--skill`). *(amended 2026-11-16, 39 D-10, D-11: live facts: pi 1.5.2's own docs say explicit `--skill` paths still load under `--no-skills`, so pi is the one verified by-path host; claude, copilot and cursor-agent have an `--add-dir` flag whose effect on a read-only lane is unverified until the execute-start spike, so they inline; a Claude built-in such as `simplify` has no file anywhere and cannot be inlined, so only a native lane of its host runs it and every other lane gets a named note; the file-editing pass after approval is opt-in and off by default, needs owner confirmation)*
     *(amended 2026-11-23, 39-SPEC "Live facts added 2026-11-23": Phase 37 shipped the runner's skill and MCP flags, so lens delivery rides --skill-name and --skill-path, the MCP pick writes a run-scoped --mcp-config file, and the runner template goes 11 to 12 in the phase's last code wave; the owner confirmed the default-off file-editing pass with a diff the owner accepts, OWNER-DECISIONS-2026-11-16.md:52-54, so criterion 3's owner-confirmation clause is settled)*
  4. A prompt larger than a lane's known context window (the lane's own runtime's value from the Phase 35 catalog, or a per-(runtime, model) override in `[models]`; *amended 2026-11-16, 35 D-09*) is refused for that lane with a named reason and never trimmed; an unknown window is not capped and shows as unknown; a value embedded in a prompt (file list, lens path) with a control character, or a path outside the repository or skill roots, is rejected, each covered by a fixture. *(added 2026-11-16, GSD lane-handling study)*
  5. Every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation. *(amended 2026-11-07, 32.1 D-01: `ai-kit-spec-review`, below the bar at the Phase 32 baseline (75.2 C), was deferred here from batch 32.2; it reaches the bar, with its Markdown scenarios converted to new-shape evals and with tests, in whichever of Phases 39-40 first changes its SKILL.md, and no later than Phase 40's close)* *(amended 2026-11-20, 36 plan time: Phase 36 changes `ai-kit-spec-review`'s SKILL.md first and brings it to the bar in loop 36; this phase keeps that bar with no regression beyond judge variation, and brings it there only if Phase 36 recorded it below the bar after three rounds)*

**Plans**: 19/19 plans complete in 13 waves *(planned 2026-11-23; the two runner plans 39-02 and 39-05 run one after the other; the live runner copy is re-rendered only by 39-17; 39-18, the judge loop, and 39-19, the closing gate with the final `make test`, are orchestrator actions)*

Plans:
- [x] 39-01-PLAN.md (wave 1): shared skill table module, roles, seed file `references/skill-roles.json`, `[skills.roles]` reader
- [x] 39-02-PLAN.md (wave 1): runner `laneCapabilities` and the `cross-ai: capabilities` line, row capability forms in `--describe`
- [x] 39-03-PLAN.md (wave 2): embedded-value validator, refusal reasons, shared control-character fixture
- [x] 39-04-PLAN.md (wave 2): per-host skill and MCP-name scan, `skill-table` command
- [x] 39-05-PLAN.md (wave 3): runner skill flags checked against the validator's control-character set
- [x] 39-06-PLAN.md (wave 4): token estimate, window accessor, refusal record and exit 65
- [x] 39-07-PLAN.md (wave 3): skill and MCP flags through `RunnerSpec`, lane facts parsed from `--print-argv`
- [x] 39-08-PLAN.md (wave 3): `classify-skills` (jev advisory), `confirm-skill-role`, one config folder lock
- [x] 39-09-PLAN.md (wave 4): curated-config `skill_roles`, the derived lens visibility, its propose-and-confirm commands
- [x] 39-10-PLAN.md (wave 4): the capability block builder and the summary line
- [x] 39-11-PLAN.md (wave 5): lens selection, pre-checks and budget, the MCP pick and its run-scoped file
- [x] 39-12-PLAN.md (wave 6): dispatch wiring, pre-spawn refusal, `capability-block` command
- [x] 39-13-PLAN.md (wave 7): one builder for three entry points, spec-config summary lines, adapter refusal catch
- [x] 39-14-PLAN.md (wave 8): opt-in after-approval edit pass, `edit-lens-pass`
- [x] 39-15-PLAN.md (wave 9): spec-review SKILL.md, references and doc-contract tests
- [x] 39-16-PLAN.md (wave 10): spec-config sorting step, config docs, READMEs, dated cross-phase notes
- [x] 39-17-PLAN.md (wave 11): template 11 to 12, live copy re-rendered, shard times re-recorded
- [x] 39-18-PLAN.md (wave 12): judge loop for the changed skills (orchestrator action)
- [x] 39-19-PLAN.md (wave 13): closing gate: dated-note check, scans, `make test` (orchestrator action)

### Phase 39.1: Remove the grok runtime (INSERTED)

**Goal**: The grok CLI is no longer a runtime ai-kit knows, detects, builds commands for or tests; its models stay usable as models of opencode, pi and cursor-agent. *(inserted 2026-11-19, owner decision: a rare runtime that adds no value is not worth maintaining, its models run from more flexible runtimes and cursor-agent may replace it; no SPEC yet, the owner decides when to run it)*
**Depends on**: Phase 39 (the runner, the capability blocks and the runtime-table edits of Phases 35 to 39 finish first, so the removal touches one stable shape; it is numbered after 39 because the unit flow puts a new unit on top of the stack)
**Requirements**: RUN-15
**Code anchors**: `skills/ai-kit-spec-review/ai_kit_spec/detection.py` (the grok runtime row), `commands.py` (`build_grok_command`), `cli.py`, `vendor.py`, `config_io.py`, `execute_selection.py`, `tooling_guidance.py`, `gsd_tools.py`; `skills/ai-kit-spec-review/references/cross-ai.mjs` (one mention), `references/cli-profiles/grok.md`, `references/cross-ai-dispatch.md`; `skills/ai-kit-spec-config/SKILL.md` and `references/cli-model-selection.md`; `skills/ai-kit-spec-review-checklist/SKILL.md`; curated-config (`cli.py`, `preference_match.py`, `model_detect.py`); `README.md`, `tools/run_unittest_parallel.py`; tests `test_ai_kit_spec.py`, `test_ai_kit_spec_runtimes_table.py`, `test_runtime_list_drift.py`, `test_curated_config_*` and the `runtimes.json` and `model-catalog.json` fixtures. Grok MODELS (`tests/fixtures/cursor_models.txt`, `cursor-agents/grok-worker.md`, a Cursor subagent pinned to a grok model) stay unless the owner says otherwise.
**Success Criteria** (what must be TRUE):
  1. No code, test, profile, table row, doc or skill text names grok as a runtime, and a test fails when a runtime list, command builder or profile names it again; grok models listed by opencode, pi or cursor-agent still appear in the catalog as models of those runtimes.
  2. A config that still names the grok runtime gets one clear message naming the replacement runtimes and the re-save command, and a lane that names it is reported as removed and never run.
  3. The "grok is not a target" notes of Phases 36, 37 and 38.1 are superseded by this removal, and the pending todo "Cursor subagents pinned to non-fast composer-2.5 and grok" is re-read: its grok half (a model, not the runtime) is kept or dropped explicitly.
  4. Every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation.

**Plans**: 13/13 plans complete
- [x] 39.1-01-PLAN.md (wave 1): unknown-runtime pins, `REMOVED_RUNTIMES` and message helper, stale lane dropped at load after the layer merge, refused at save
- [x] 39.1-02-PLAN.md (wave 2): `build-command` and `detect-runtimes` report the removed runtime; grok command builder deleted; config-status and silent previews
- [x] 39.1-03-PLAN.md (wave 3): grok table row removed with every mirror list (host CLIs, scrub signals, template `scrubEnv`, drift exceptions)
- [x] 39.1-04-PLAN.md (wave 4): `runner` field, `_RUNNER_RUNTIMES` and runner-formula branches deleted (D-01)
- [x] 39.1-05-PLAN.md (wave 5): skill text: ai-kit-spec-config, ai-kit-spec-review-checklist, model selection, resolution stops
- [x] 39.1-06-PLAN.md (wave 6): grok CLI profile deleted; cursor profile, dispatch reference and code comments reworded
- [x] 39.1-07-PLAN.md (wave 7): spec-review tests use invented ids instead of grok as a runtime
- [x] 39.1-08-PLAN.md (wave 8): curated-config fixture loses its grok runtime row; tests use an invented id
- [x] 39.1-09-PLAN.md (wave 9): arch guard against grok returning as a runtime, with non-vacuity class
- [x] 39.1-10-PLAN.md (wave 10): dated amendments in 36, 37 and 38.1 documents; todos resolved
- [x] 39.1-11-PLAN.md (wave 11): template 12 to 13, live copy re-rendered, shard times re-recorded (D-05)
- [x] 39.1-12-PLAN.md (wave 12): judge loop for the changed skills (orchestrator action)
- [x] 39.1-13-PLAN.md (wave 13): closing gate: installed-layout check, suites, RUN-15 checked (orchestrator action)

### Phase 39.2: Spec-discuss branch strategy for stacked units (INSERTED)

**Goal**: The spec-discuss skill and the fold tool give an orchestrator a clear way to know which branch holds which phase's documents and how to return to it, with checks. *(inserted 2026-11-23, owner decision; SPEC written 2026-11-23, `39.2-SPEC.md`, 10 requirements)*
**Depends on**: Phase 39
**Requirements**: the 10 numbered requirements of `39.2-SPEC.md`, cited in plans as `39.2-R1` to `39.2-R10`; JDG-04 for R10 *(amended 2026-11-24, 39.2 planning: the SPEC defined its requirements but no REQUIREMENTS.md id was registered; the plans cite the SPEC numbers and register no new id)*
**Success Criteria** (what must be TRUE; seeded from the 2026-11-23 requirement candidates and finalized by `39.2-SPEC.md`, which wins where the two differ):
  1. Each file is committed on the branch of the lowest open unit that owns it: a phase's own SPEC, CONTEXT and log on its unit; a cross-phase amendment on the amended phase's branch; REQUIREMENTS, ROADMAP, STATE and the goal file on the lowest open unit; the units above are restacked after each phase step. Test: an eval over three phases where the third amends the first ends with the amendment on the first unit, visible on all three, and no restack conflict.
  2. A read-only where-am-I step runs at setup and before each phase: current branch, stack order with unit states, and the branch holding each phase's documents; it never edits the stack record. Test: a doc-contract test pins the step; an eval checks the printed fields.
  3. Every later step that reads or writes phase N's files first runs `fold.py start --phase N` (reuse and checkout) and `fold.py guard --phase N`; the goal-prompt rails say the same for planning or executing an earlier phase. Test: an eval "plan the first phase after the chain" reads nothing from the top branch.
  4. The end report states the branch the checkout is left on (the lowest phase of the range), the stack order with tips, which branch holds each phase's documents, the goal file's path and branch, and every `unit flow off` line. Test: a doc-contract test pins the fields.
  5. Before the first `start`, the run stops with a reason when GSD's `git.branching_strategy` is not `none` and the branch name GSD gives the phase differs from the unit branch the fold flow creates for it, or when HEAD is an unrecorded branch with commits the trunk lacks; the agent moves no branch, edits no record and writes no config. Test: fixture repos, each refused with its reason; strategy `none` and a `phase` template that renders the unit's own name proceed. *(amended 2026-11-24, 39.2 planning, from SPEC R5 as confirmed by the owner 2026-11-23: ai-kit's own `phase` template renders the unit names, so a rule that stops on any strategy other than `none` would stop ai-kit's own runs)*
  6. The fold tool restacks the units above after a plain commit on a lower unit (no fold rewrite, no push), offers a read-only all-units view, and names a stale parent unit instead of `no_trunk`. Test: fixture-repo tests for each, with non-vacuity cases.
  7. A recipe table in a spec-discuss reference maps each refusal or symptom (`ref_mismatch`, `wrong_parent`, `plan_not_carried`, `branch_missing`, stale unit, GSD branching on, unrecorded HEAD branch, inserted phase below open units, paused restack) to the next step. Test: a doc-contract test checks every listed reason appears with an action.
  8. The changed SKILL.md files meet the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation.

**Requirement candidates (captured 2026-11-23, owner request)**: spec-discuss branch strategy for stacked units. No v2.0 phase edits `ai-kit-gsd-spec-discuss` today; inserted as this phase on 2026-11-23, owner decision. Source: `.planning/todos/pending/2026-11-23-spec-discuss-branch-strategy-after-the-chain.md`.

**Plans**: 10/10 plans complete

- [x] 39.2-01-PLAN.md (wave 1): tracer: `fold.py show --all`, the read-only all-units view (R7)
- [x] 39.2-02-PLAN.md (wave 1): `branch_preflight.py`, the GSD branch-name and unrecorded-HEAD start-time checks (R5)
- [x] 39.2-03-PLAN.md (wave 2): `fold.py restack` restacks the units above a moved lower unit, locally, never pushed (R6)
- [x] 39.2-04-PLAN.md (wave 3): `start` refusals `stale_parent` and `unrecorded_head`, fold docs, evals and README row (R5, R8)
- [x] 39.2-05-PLAN.md (wave 4): `references/branches.md`: where-am-I shape, write steps, recipe table, end-report template (R1, R2, R4, R9)
- [x] 39.2-06-PLAN.md (wave 5): spec-discuss SKILL.md branch rules, ownership rule, end report, README row (R1-R5, R8, R9)
- [x] 39.2-07-PLAN.md (wave 6): seven spec-discuss evals (R1-R5, R8)
- [x] 39.2-08-PLAN.md (wave 6): goal-prompt rail line for going back to an earlier phase (R3)
- [x] 39.2-09-PLAN.md (wave 7): judge loop for the changed skills (orchestrator action, JDG-04)
- [x] 39.2-10-PLAN.md (wave 8): closing gate: installed-layout check, suites, ROADMAP tick (orchestrator action)

### Phase 40: Resilient review sized by jev

**Goal**: A review survives a failing lane, and jev sizes the review and classifies disagreements before the owner is asked.
**Depends on**: Phase 39
**Requirements**: REV-01, REV-02, REV-06, REV-07, REV-08 *(REV-01 amended 2026-11-16, free-lane pool study: selection also reads the blocked-until record; confirmed by the owner 2026-11-25, was PROVISIONAL)*
*(The superpowers fold-step finding was added 2026-11-03 from Phase 29's decision D-03.)*
**Code anchors**: `skills/ai-kit-spec-review/SKILL.md` loop, `ai_kit_spec/reviewer_dispatch.py`, `quota.py`, `routing.py` (`route_all`); `skills/ai-kit-spec-review-fixer/SKILL.md`; jev through the shared client; new: lane ping before a round, beside `route_all` in `routing.py` and `dispatch_reviewer`; docs: `references/apply-findings.md`, `references/loop-diagram.md`
**Success Criteria** (what must be TRUE):
  1. When a lane fails mid-review, spec-review switches to the next lane in the user's preference order and the review finishes. *(amended 2026-11-16, 36 D-16, D-19, owner directive on free models: a lane the owner flagged `usage_limited` in spec-config (a free model often has a daily cap) switches at once, without waiting, to the first unflagged lane of the same role in the role's order, read through `lane_usage_limit` and `lane_fallback`; a lane without the flag never switches on its own, and a direct lane stops at once on quota per 38.1 D-12; which classes justify a switch is this phase's call)* *(amended 2026-11-16, free-lane pool study, 38.1 D-23 to D-27 and 36 D-20 to D-22; confirmed by the owner 2026-11-25, was PROVISIONAL: lane selection skips a lane whose pool's blocked-until time (38.1 record) has not passed and takes the fallback through `lane_fallback`, which names a lane of a different pool; the first selection after that time tries the lane once, and a second failure renews the record under the 38.1 rule; a free lane is never replaced by another free model of the same pool)*
  2. jev classifies reviewer-fixer disagreements and gray areas before the owner is asked; without jev the owner is asked as before.
  3. jev picks the reviewer and one or two lanes for a plan from files touched, complexity, task count and category, on top of deterministic signals (security, data, irreversible operations), and the review log shows why.
  4. Before a review or judge round each chosen lane is pinged; a fake blocked lane is replaced from the owner's order, the round continues with at least one lane, and the log records which lanes judged.
  6. A superpowers plan fixture without an explicit fold step at its end gets a spec-review finding, and the same plan with the step gets none. *(added 2026-11-03, 29 D-03)*
  5. Every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation. *(amended 2026-11-07, 32.1 D-01: `ai-kit-spec-review` reaches the bar with new-shape evals and tests by this phase's close if Phase 39 did not bring it there)* *(amended 2026-11-20, 36 plan time: Phase 36 brings it to the bar first; this phase keeps it with no regression beyond judge variation, or brings it there if neither Phase 36 nor Phase 39 did)*
  7. Lane pings run at once, each with its own timeout, and every ping or lane failure records a reason from one closed list; a test fails when a key is added or removed without the list changing. *(added 2026-11-16, GSD lane-handling study)*
  8. A review in which a lane was replaced, failed or never resolved is reported partial with the lanes that judged, never as a clean run, and one lane's failure never cancels another lane's result (fake lanes cover each case). *(added 2026-11-16, GSD lane-handling study)*

**Plans**: 13/13 plans complete in 13 waves *(planned 2026-11-25; the plans run one after another because nearly every plan touches `ai_kit_spec/cli.py`; 40-12, the judge loop, and 40-13, the closing gate with the final `make test`, are orchestrator actions; the blocked-until read was confirmed by the owner 2026-11-25)*
- [x] 40-01-PLAN.md
- [x] 40-02-PLAN.md
- [x] 40-03-PLAN.md
- [x] 40-04-PLAN.md
- [x] 40-05-PLAN.md
- [x] 40-06-PLAN.md
- [x] 40-07-PLAN.md
- [x] 40-08-PLAN.md
- [x] 40-09-PLAN.md
- [x] 40-10-PLAN.md
- [x] 40-11-PLAN.md
- [x] 40-12-PLAN.md
- [x] 40-13-PLAN.md

### Phase 41: Superpowers adapter refactor with spec-config handoff

**Goal**: The superpowers execute adapter has one resume path and one stop path, hands off to spec-config when unconfigured, and every executor brief carries the gates.
**Depends on**: Phase 36, Phase 37, Phase 40 *(amended 2026-11-23, 41 D-07: the executor switch of EXE-09 reuses the flagged-lane switch module that Phase 40 builds)*
**Requirements**: EXE-01, EXE-04, EXE-05, EXE-08, EXE-09 *(EXE-09 added 2026-11-16, free-lane pool study; confirmed by the owner 2026-11-25, was PROVISIONAL)*
**Code anchors**: `skills/ai-kit-spec-execute-superpowers/ai_kit_spec_superpowers/dispatch_injection.py` (`compute_resume_exclusions`, `dispatch_superpowers_task`, `classify_dispatch_failure`, `implementer_status`), `cli.py`, `ai-kit-spec-superpowers.py`; `ai_kit_spec/execute_dispatch.py`, `execute_selection.py`; executor brief template (file unknown until research); real-home guard `AI_KIT_REFUSE_REAL_HOME` in `tools/setup.py`; the runner's execute argv in `cross-ai.mjs` (`runCli`) and `ai_kit_spec/runner_dispatch.py` (`RunnerSpec`); new: before-and-after audit of real host-config modification times; docs: superpowers `SKILL.md` and `references/`
**Success Criteria** (what must be TRUE):
  1. The adapter keeps one pinned-resume path and one owner-stop path, and with no config it hands off to spec-config (this code changes once, in this phase). *(amended 2026-11-16, 36 D-03: the adapter's first step already holds the shared `config-status` check and the three-answer ask after Phase 36 (HUB-01); this phase keeps that block while it refactors the resume and stop paths, and decides whether the escalation flags of Phase 36 gate rounds 4 and 5)*
  2. With no configured executor available and the fallback flag on, a task runs on the session's own model with jev choosing haiku or sonnet; with the flag off, the error names spec-config as the fix.
  3. Every executor brief lists the unit and arch gates and the commit guard block, and its verify lines pass when a tool prints a version banner; clean-tree checks ignore the owner's config file, the progress counter matches the tasks done, and the agent-branch allow-list applies the same way on every path. *(amended 2026-11-25 after research, 41-SPEC amendments 1 and 6: "executor brief" is ai-kit's shared `dispatch_guidance.py`, while the runner's `EXEC_PREAMBLE` is unchanged and returned to the owner; the gates block judges a gate by its exit code so a banner never fails it; the caller-fed commit guard names the owner's config paths for clean-tree checks; a superpowers dispatch reports `coverage=n/a` by design because its prompt carries no `<task>` block, so no counter claims progress it cannot see; no ai-kit code holds an agent-branch regex, and one caller-fed guard block reaches the first, fix-round, resumed and native dispatch identically)*
  4. In an ai-kit checkout every executor lane runs with `AI_KIT_REFUSE_REAL_HOME=1`, and a fake lane that touches a real host config is reported from the before-and-after modification times.
  5. Every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation.
  6. When an execute lane stops on a quota error, the superpowers adapter reads `lane_usage_limit` and `lane_fallback` of Phase 36 and the pool's blocked-until record of Phase 38.1: a flagged lane moves at once to a fallback lane of a different pool, a lane whose blocked-until time has not passed is skipped at selection, the first selection after that time tries it once, and an unflagged lane keeps stopping and reporting; each case is covered by a fake-lane fixture. *(added 2026-11-16, free-lane pool study; confirmed by the owner 2026-11-25, was PROVISIONAL; this criterion was missing: 36 D-16 handed the executor reading to this phase without a criterion)*

**Plans**: 14/14 plans complete in 14 waves *(planned 2026-11-25; the plans run one after another because nearly every plan touches the adapter's `cli.py`, its SKILL.md or a shared lane module; 41-07 changes the runner template and 41-08, an orchestrator action, re-records the self-test times, bumps the template version and re-renders the live runner copy, with no checkpoint between them; 41-13, the judge loop, and 41-14, the closing gate with the final `make test`, are orchestrator actions)*
- [x] 41-01-PLAN.md
- [x] 41-02-PLAN.md
- [x] 41-03-PLAN.md
- [x] 41-04-PLAN.md
- [x] 41-05-PLAN.md
- [x] 41-06-PLAN.md
- [x] 41-07-PLAN.md
- [x] 41-08-PLAN.md
- [x] 41-09-PLAN.md
- [x] 41-10-PLAN.md
- [x] 41-11-PLAN.md
- [x] 41-12-PLAN.md
- [x] 41-13-PLAN.md
- [x] 41-14-PLAN.md

### Phase 42: Code review after execution and jev-picked executors

**Goal**: Implementation is reviewed and fixed in a capped loop with the same lanes as spec review, jev picks each executor, and lanes reuse their transport.
**Depends on**: Phase 40, Phase 41
**Requirements**: EXE-02, EXE-03, EXE-06, EXE-07, LENS-02
**Code anchors**: `ai_kit_spec_superpowers/task_classification.py`, `dispatch_injection.py`; `ai_kit_spec/execute_selection.py`; new: capped code-review loop, lane-transport chooser and herdr pane transport, session-id spike record; new: lane-result classifier through the shared jev client, used by `ai_kit_spec/reviewer_dispatch.py` and `dispatch_injection.py` (`implementer_status`); herdr result file and pane sweep; docs: superpowers `SKILL.md`
**Success Criteria** (what must be TRUE):
  1. After implementation, superpowers' `requesting-code-review` runs and ai-kit's capped loop iterates with the same review lanes until the review passes or the cap stops it; jev classifies the gray areas at `receiving-code-review`'s stop-and-discuss point before the owner is asked.
  2. jev picks the executor for a plan or task from what is available (router lite or strong coding models, haiku or sonnet at low, medium or high effort, composer on Cursor, a cheap Copilot model), and the run log shows the pick and why; plans written for a lite executor follow lite instructions.
  3. A spike on session ids and headless resume is recorded; each lane's transport (subprocess, resumed session, herdr pane) is chosen per lane, reused within a plan and renewed after a set number of rounds; this covers execute, spec-review and code-review lanes; a herdr lane reports through a result file, its pane closes at plan close, and a start-of-run sweep closes leftover ai-kit panes. *(amended 2026-11-16, re-run 2, 37 D-27: this transport covers the interactive-agent, TUI-app and e2e cases and pane reuse within a plan; a runner-hosted headless lane (Phase 37 RUN-12) already closes its own tab per call, so this phase reads Phase 37's protocol (the `aikit:<role>:<runtime>:<token>` label, the run directory files, the exit file or result file as the only verdict) instead of defining a second one; live facts for the interactive form: opencode's TUI takes no model flag, `agent prompt --wait` returns a state and no reply, and a free lane's limit event is visible only to the headless command)* *(amended 2026-11-16, re-run 2, 38 D-25 and D-27: the "start-of-run sweep" already exists in the runner, Phase 38 RUN-13, and the runner's `--sweep` serves it; this phase writes the same `run.json` record and label for every pane it opens and calls `--sweep` instead of a second sweep, and the pane reuse it adds needs its own record rule)* *(amended 2026-11-27, owner decision: the resume spike was skipped; every resume label stays unverified and no runner label flips; the spike is backlog Phase 999.36)*
  4. The post-execution code review loads `ponytail-review`, and `impeccable` when the diff touches UI, from the role-keyed table on the same lanes as spec review; with a lens absent the review still runs and notes it.
  5. jev classifies each lane result (execute: done, partial or another round; review: severity fit by kind, test tier, reproducibility, end-user reach, MVP versus production) before the loop continues; without jev a deterministic default decides and the log says which did.
  6. Every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation.

**Plans**: 12/12 plans complete in 12 waves *(planned 2026-11-27; the plans run one after another because nearly every plan touches the adapter's `cli.py`, its SKILL.md or a shared `ai_kit_spec` module; 42-01, which records the owner's skip of the resume spike (2026-11-27), 42-11, the judge loop, and 42-12, the closing gate, are orchestrator actions)*
**Wave 1**
- [x] 42-01-PLAN.md

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 42-02-PLAN.md

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 42-03-PLAN.md

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 42-04-PLAN.md

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 42-05-PLAN.md

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 42-06-PLAN.md

**Wave 7** *(blocked on Wave 6 completion)*
- [x] 42-07-PLAN.md

**Wave 8** *(blocked on Wave 7 completion)*
- [x] 42-08-PLAN.md

**Wave 9** *(blocked on Wave 8 completion)*
- [x] 42-09-PLAN.md

**Wave 10** *(blocked on Wave 9 completion)*
- [x] 42-10-PLAN.md

**Wave 11** *(blocked on Wave 10 completion)*
- [x] 42-11-PLAN.md

**Wave 12** *(blocked on Wave 11 completion)*
- [x] 42-12-PLAN.md

### Phase 43: curated-config reads docs at the installed tag

**Goal**: curated-config reasons from the open-gsd docs of the installed version and asks its questions as one grouped cascade.
**Depends on**: Phase 32.4
**Requirements**: CUR-01, CUR-02, CUR-10
**Code anchors**: `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/gsd_catalog.py` (`resolve_gsd_tools_path`), `inventory.py`, `cli.py` (question flow), `claude_md_detect.py`, `frontend_detect.py`; new: version-tagged docs fetcher cached under `.aikit/`; the kept v1 path in curated-config `cli.py` (v1 subcommand list unknown until research); new: v1 run record on a fixture project and decision record; docs: curated-config `SKILL.md`
**Success Criteria** (what must be TRUE):
  1. curated-config reads open-gsd docs at the installed version's tag, cached per version under `.aikit/`, and offers a local update only when the changelog makes it worth it, labeled by impact.
  2. Questions come grouped in a cascade: MVP, UI, granularity beside MVP, runtime (Claude preferred, asking when another host is detected), base branch detected from the merge flow.
  3. A recorded run of each v1 curated-config subcommand on a fixture project backs an owner decision to keep, merge or remove each one; no v1 code is removed before its run is recorded.
  4. Every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation.

**Plans**: 11/11 plans complete in 11 waves *(planned 2026-11-27; the plans run one after another because nearly every plan touches curated-config's `cli.py`, its SKILL.md or the new modules the next plan builds on; 43-09, the judge loop, 43-10, the owner's v1 decisions, and 43-11, the closing gate, are orchestrator actions)*
**Wave 1**
- [x] 43-01-PLAN.md

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 43-02-PLAN.md

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 43-03-PLAN.md

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 43-04-PLAN.md

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 43-05-PLAN.md

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 43-06-PLAN.md

**Wave 7** *(blocked on Wave 6 completion)*
- [x] 43-07-PLAN.md

**Wave 8** *(blocked on Wave 7 completion)*
- [x] 43-08-PLAN.md

**Wave 9** *(blocked on Wave 8 completion)*
- [x] 43-09-PLAN.md

**Wave 10** *(blocked on Wave 9 completion)*
- [x] 43-10-PLAN.md

**Wave 11** *(blocked on Wave 10 completion)*
- [x] 43-11-PLAN.md

### Phase 44: curated-config writes the agreed settings

**Goal**: On a fixture project, curated-config writes the agreed profile, routing, models, effort, skills and graph flags through `gsd-tools` and removes nothing it did not plan.
**Depends on**: Phase 43, Phase 39 (shared role-keyed skill table)
**Requirements**: CUR-03, CUR-04, CUR-05, CUR-07, CUR-08, CUR-09, LENS-03
**Code anchors**: curated-config `presets.py`, `recommend.py`, `roles.py`, `critical_agents.py`, `workflow_defaults.py`, `plan_edit.py`, `apply.py`, `skills.py` (`resolve`, `proposals`); `ai_kit_spec/gsd_tools.py` (`GsdTools`); the Phase 39 role-keyed table; `followups.py` (`effort_sync_argv`, `EFFORT_SYNC_HOSTS`) for the per-directory effort sync; `workflow_defaults.py` for `workflow.use_worktrees` and the plan-checker keys (GSD's own default unknown until research); docs: curated-config `SKILL.md`
**Success Criteria** (what must be TRUE):
  1. It sets the balanced profile, dynamic routing, tier models and per-agent models and effort classified with jev, all through the project's `gsd-tools` with effort values validated, and a test shows a setting it did not plan survives.
  2. UI phases and review are on only for UI projects, cross-AI execution asks for confirmation, `response_language` is English, `claude_md_path` names a real AGENTS.md, branch per phase and intel are on; `workflow.use_worktrees` stays on unless the owner turns it off, and the cases where GSD itself turns it off are stated.
  3. Skills are assigned to GSD agents by responsibility from the skills actually available, through the shared role-keyed table.
  4. With graphify installed it turns on `graphify.enabled` and `graphify.auto_update` and says what they do; it never leaves the graph switched off silently.
  5. It proposes the lens wiring from the skills present (`impeccable` only for UI projects, plugin skills only on runtimes that can load them), and run on ai-kit itself it proposes no change to that wiring.
  6. After an effort change it runs `effort sync --apply` for the checkout and a worktree session's launch directory and reports any agent file left with the old effort (fixture with two agents directories).
  7. It sets the GSD keys that make the plan checker re-read a plan amended by review before execution, citing the installed GSD docs, or records that GSD already does this and writes nothing.
  8. Every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation.

  *(Compatibility clarification 2026-12-13, criterion 1: Phase 22 D-07/R5's blank Pi resolver model under `omit` was verified on GSD 1.17 and in independent isolated published-package probes on 1.21.0 with `GSD_RUNTIME=pi` and the same `omit`/`sonnet` input. Version 1.22.0 canonicalized Pi in `runtime-name-policy.cjs`; 1.22, 1.23 and 1.24 CLI probes return the live runtime tier model. Verify explicit per-agent tiers and plan/live table IDs on modern versions with a non-vacuous changed-`sonnet` control, rather than omitting `omit`; retain the verified blank expectation for earlier versions. Session-wide request-hook steering via `pi.sonnet` is independent; live provider acceptance was not tested.)*

**Plans**: 11/11 plans complete in 11 waves *(planned 2026-11-28; the plans run one after another because nearly every plan touches curated-config's `recommend.py`, `apply.py`, its SKILL.md or the modules the next plan builds on; 44-10, the judge loop, and 44-11, the closing gate, are orchestrator actions)*
**Wave 1**
- [x] 44-01-PLAN.md

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 44-02-PLAN.md

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 44-03-PLAN.md

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 44-04-PLAN.md

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 44-05-PLAN.md

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 44-06-PLAN.md

**Wave 7** *(blocked on Wave 6 completion)*
- [x] 44-07-PLAN.md

**Wave 8** *(blocked on Wave 7 completion)*
- [x] 44-08-PLAN.md

**Wave 9** *(blocked on Wave 8 completion)*
- [x] 44-09-PLAN.md

**Wave 10** *(blocked on Wave 9 completion)*
- [x] 44-10-PLAN.md

**Wave 11** *(blocked on Wave 10 completion)*
- [x] 44-11-PLAN.md

### Phase 44.1: jev falls back to the host advisor on low confidence (INSERTED)

**Goal**: When jev-fast-decision answers an item with low confidence (from Laya or TypeSafe), the agent that asked consults its host's advisor tool, where the host has one, before it decides, instead of deciding alone. *(inserted 2026-11-23, owner request: "when Laya or jev have low confidence, use the advisor model instead"; no SPEC yet)*
**Depends on**: Phase 44 *(numbered after the stack top as the unit flow requires; it amends the "no jev or low confidence" wording of the jev skill text and the agent-run callers, so it needs its own SPEC)* *(amended 2026-11-23, 44.1 discuss: the Phase 40 to 44 low-answer paths are code defaults or owner questions and stay unchanged, owner decision)*
**Requirements**: JEV-14
**Code anchors**: `skills/jev-fast-decision/SKILL.md` (description and result recipe, line 38: "`needs_fallback: true` → you decide that item with your own reasoning"), `reference.md`, `scripts/jev_review.py` and `jev_ladder.py` (the answer shape: `needs_fallback`, `forced`, errors); `skills/ai-kit-gsd-spec-discuss/references/decision-table.md` and `SKILL.md` §3 and §4 ("own reasoning" rows); the callers that treat a low answer as "rule-based default": `skills/ai-kit-spec-goal-prompt/`, `tools/hooks/precompact_core.py`, `skills/ai-kit-commit-fold/` (scripted, no advisor possible); tests `tests/test_jev_fast_decision.py` and the doc-contract tests of each caller
**Success Criteria** (what must be TRUE; seeded from the owner's request, the SPEC step finalizes them):
  1. One rule, stated once in `jev-fast-decision`'s SKILL.md and chained by every agent-run caller: a confident answer is advisory evidence; a low answer (`needs_fallback`, a forced answer, an error or no answer) goes to the host's advisor tool when the host has one, and to the agent's own reasoning only when it has none; the final decision stays the agent's. Test: a doc-contract test pins the rule and the callers' wording. *(amended 2026-11-29, 44.1 planning: "an error" is an item error of a call that returned; no answer at all (jev absent, off or every backend down) keeps today's path, and own reasoning also applies when the `[jev] advisor_fallback` switch is false (44.1-SPEC requirements 2 and 4))*
  2. A script that runs without an agent (the hooks, the fold tool's ladder, the runner side) keeps its rule-based default and never calls an advisor. Test: a guard test over the scripted callers.
  3. The decision log records who decided from one closed list (jev confident, advisor, own reasoning, default) and a test locks the list.
  4. A host with no advisor tool (the hosts other than Claude Code are unverified) is named as a gap, falls back to own reasoning, and an eval covers both cases; no step sends the advisor a code, diff, config value or secret beyond what the session already holds, and the skill text states that the advisor sees the whole conversation.
  5. Every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation.

**Plans**: 7/7 plans complete in 7 waves *(planned 2026-11-29; serial because each slice builds on the text and tests of the one before (switch, rule, spec-discuss, goal-prompt and commit-fold with the guard, evals); 44.1-06, the judge loop, and 44.1-07, the closing gate, are orchestrator actions)*
**Wave 1**
- [x] 44.1-01-PLAN.md

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 44.1-02-PLAN.md

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 44.1-03-PLAN.md

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 44.1-04-PLAN.md

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 44.1-05-PLAN.md

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 44.1-06-PLAN.md

**Wave 7** *(blocked on Wave 6 completion)*
- [x] 44.1-07-PLAN.md

### Phase 44.2: worked skills reach grade A (INSERTED)

**Goal**: Improve the eleven skills judged below A in Phases 39.1 through 44.1. Pursue A under decisions D-09 through D-13. The owner accepted the eight remaining B grades under D-14 on 2026-12-02. The closing verification still applies. Skills: ai-kit-spec-config, ai-kit-gsd-curated-config, ai-kit-spec-execute-superpowers, jev-fast-decision, ai-kit-gsd-spec-discuss, ai-kit-spec-goal-prompt, ai-kit-commit-fold, then ai-kit-cross-ai, ai-kit-spec-review, ai-kit-spec-review-fixer and ai-kit-spec-review-checklist.
**Depends on**: Phase 44.1
**Requirements**: JDG-04
**Success Criteria** (what must be TRUE):
  1. JDG-04 applies. Keep the recorded outcomes and fixes under [decisions D-09 through D-14](phases/44.2-worked-skills-reach-grade-a/44.2-CONTEXT.md). Only goal-prompt received permission for round four. Plans 05 through 11 stop at the first dual A. Prefer referee-three when available, with the native Opus fallback. D-14 accepts the final B grades without more rounds.
  2. Every open finding of each skill's last verdicts (critical to low) is fixed or refuted by a recorded run before round 1; every vendor fact a fix cites is checked against its source (dated) or reworded to check live.
  3. No feature is removed; SKILL.md caps and the pinned sentences stay; every code change carries a test.
  4. The closing gate (make test, e2e-docker, check-dogfood, the installer dry run) passes on the final candidate, and the eval worlds the plan names pass.
  5. Backlog 999.35, 999.55 and 999.59 move to Done only on a recorded A. *(amended 2026-12-13, 44.2 D-14: grade A was recorded for ai-kit-gsd-curated-config, ai-kit-spec-review-fixer and ai-kit-spec-review-checklist; the skills that closed below A keep grade B, and grade A for them stays in 999.35, 999.59, 999.62 and 999.63. This amendment records the decision; it does not mark those backlog entries Done)*
**Plans:** 11/12 plans executed *(amended 2026-12-13: all 12 plans have summaries; plan 12's summary reports gaps, so the closing gate remains open. Not closed.)*

Plans:
**Waves 1-11** *(executed; summaries on disk)*
- [x] 44.2-01-PLAN.md through 44.2-11-PLAN.md

**Wave 12** *(not closed)*
- [ ] 44.2-12-PLAN.md — closing gate (make test, e2e-docker, check-dogfood, installer dry run, eval worlds)

### Phase 44.3: Worktree startup, trust the prior close (INSERTED)

*(inserted 2026-12-13, owner decision: planning docs only; no SPEC yet)*
**Goal**: Starting work in a new worktree initializes that worktree once, then starts the work. A prior close is trusted: startup does not repeat its tests or rehearsals, and does not close or push.
**Depends on**: Phase 44.2
**Requirements**: FLOW-15
**Code anchors**: the unit-flow boundary step and `fold.py index` (FLOW-04, IDX-01); the worktree-created `post-checkout` hook from Phase 30; new: one-time worktree initialization and an on-demand missing-or-stale index refresh that keeps the manual refresh; docs: the graphify runbook, AGENTS.md Code Exploration
**Success Criteria** (what must be TRUE):
  1. Before any work in a new worktree, initialization runs once; a second start in the same worktree does not run it again.
  2. Startup trusts the prior close: it does not repeat that close's tests or rehearsals, and it does not close or push. Consent for a close or a push stays where it is.
  3. On a new worktree the indexes refresh in the background; a missing or stale index refreshes on demand. The manual refresh still works.
  4. Every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation.

**Plans**: 44.3-01 — worktree-only startup and on-demand indexing.

### Phase 44.4: decisions-advisor replaces jev-fast-decision (INSERTED)

*(inserted 2026-12-13, owner decision: planning docs only; no SPEC yet)*
**Goal**: `decisions-advisor` is the only caller entry for an advisory decision, with an optional `decisions-classifier`. The advisor offers classifier setup once and continues reasoning when the classifier is unavailable.
**Depends on**: Phase 44.3 and the Phase 44.1 low-confidence path
**Requirements**: JEV-15
**Code anchors**: `skills/jev-fast-decision/` (replaced as the caller entry; its Laya and Jev client stays); the typesafe-ai rubric; callers that chain jev-fast-decision today (`skills/ai-kit-gsd-spec-discuss/`, `skills/ai-kit-spec-goal-prompt/`, `skills/ai-kit-commit-fold/`, `tools/hooks/precompact_core.py`); the `[jev]` config including `advisor_fallback`; new: `skills/decisions-advisor/` and optional `skills/decisions-classifier/`; docs: both new SKILL.md files, the jev skill's "Not for" line
**Success Criteria** (what must be TRUE):
  1. Every caller asks `decisions-advisor`. `decisions-classifier` is optional. The advisor calls the classifier when available. Only the classifier owns the existing Laya and Jev client and applies the typesafe-ai rubric.
  2. Setup is asked once. When setup is missing, the advisor continues without classification. A test verifies advice is still available without Jev or Laya.
  3. The advisor judges an item against a clear evidence rubric. It climbs the available ladder Haiku/Luna, then Sonnet/Terra, then Opus/Sol, then Fable/Astra, and stops when the evidence is clear. A missing rung is skipped. Consent and the `[jev]` config, including `advisor_fallback`, stay as Phase 44.1 left them.
  4. Every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation.

**Plans**: 44.4-01 — classifier. 44.4-02 — advisor and caller migration.

### Phase 45: Project rules, one skill and AGENTS.md only

**Goal**: One `ai-kit-project-rules` skill replaces the seven rules skills and folds their assets, reproduces today's audit on ai-kit, assesses areas in parallel with only disjoint writes, adapts to the model it runs on, and turns a Claude-only project into an AGENTS.md project that every host loads. *(amended 2026-12-13, owner decision)*
**Depends on**: Phase 44.4, Phase 39 (role-keyed skill table for the vertical-slices runbook)
**Requirements**: RULE-01, RULE-02, RULE-04, RULE-10, RULE-11, RULE-27
*(The fold-engine move was added 2026-11-03 from Phase 29's decision D-01.)*
**Code anchors**: `skills/ai-kit-project-rules-{agents,makefile,precommit,arch,docker,cicd,all}/` and `skills/_shared/ai_kit_rules_common/` -> new: `skills/ai-kit-project-rules/` (library inside), `docs/run-book/<topic>.md` writer, model-strength modes (strong, delegated, weak) in its orchestrator; host instruction wiring through ai-kit's atomic writers (`tools/config_doctor_appliers.py` `set_jsonc_value`, `atomic_write_json`; `tools/setup.py` `_atomic_write_json`); their `tests/test_ai_kit_project_rules_*.py`, `tests/test_ai_kit_rules_common.py`, `pyproject.toml`, `tests/test_gate_scope.py` entries; `tools/setup.py` component list (wizard skills card); docs: README skills table, new SKILL.md
**Success Criteria** (what must be TRUE):
  1. `ai-kit-project-rules` replaces the seven `ai-kit-project-rules-*` skills, folds each skill's assets into the one skill, and its audit on ai-kit reproduces today's findings. *(amended 2026-12-13, owner decision: assets move with the skill)*
  2. On a fixture with only a Claude instructions file, bootstrap asks, migrates it into AGENTS.md, removes the Claude file and adds the line that loads AGENTS.local.md; the audit flags a Claude file that reappears; in a new worktree AGENTS.local.md is a link to the main checkout's file, and Claude's use of the load line stays labeled unverified until a live check records it.
  3. Runbooks land at `docs/run-book/<topic>.md` with a hash header; a developer's edit survives a second bootstrap, and a second bootstrap on an unchanged project gives no diff.
  4. Bootstrap wires every detected host that does not load AGENTS.md and AGENTS.local.md natively (for example opencode's `instructions`) through the atomic writers, a fixture test per host shows both files loaded, and a recorded owner decision settles AGENTS.local.md precedence on Claude.
  5. On a strong model the skill assesses areas in parallel and assigns disjoint files to workers while the orchestrator integrates shared files; without subagents it runs the areas in sequence; on a weak model it writes templates only with pending items labeled (a fixture test per mode). *(amended 2026-12-13, owner decision: parallel assessment, disjoint worker writes)*
  6. The new skill has evals, trigger queries and tests and passes the judge bar (JDG-04).
  7. The commit-fold engine from Phase 29's temporary `ai-kit-commit-fold` skill lives inside `ai-kit-project-rules`; `skills/ai-kit-commit-fold/` is gone, and the GSD wave-end extension and the superpowers adapter reach the engine in its new home with their tests unchanged in what they assert. *(added 2026-11-03, 29 D-01)* *(amended 2026-11-07, owner decision, RULE-27: `ai-kit-commit-fold` is excluded from the Phase 32 re-judge because this phase absorbs it; its folding policy moves with the engine, feeds Phase 47's end-of-unit playbook (RULE-17), and criterion 6's judge run covers the absorbed fold text)*

**Plans**: TBD

### Phase 45.1: Project rules, generated top rules and never list (INSERTED)

**Goal**: The block the rules skill writes into a project's AGENTS.md tells every agent how to build, test, talk to the owner and run unattended, and what never to do, with the reasons.
**Depends on**: Phase 45
**Requirements**: RULE-03, RULE-12, RULE-13, RULE-14, RULE-15, RULE-24, RULE-26, RULE-32, RULE-33, DESIGN-02 *(RULE-33 added 2026-11-16, owner decision)*
**Code anchors**: generated-block writer in `skills/ai-kit-project-rules/` (new in Phase 45); *(added 2026-11-16, RULE-33: new: the language section template in that writer, an audit rule for a missing section and a reader of the host's memory entries (Claude Code's per-project memory folder holds `MEMORY.md` and one file per entry, seen on this machine on 2026-11-16; the location for other hosts is unverified), with synthetic fixtures only)* report formatting carried over from `skills/ai-kit-project-rules-agents/ai_kit_project_rules_agents/rule_checker.py` (`check_workflow_rules`) and `rules.py`; the Phase 39 role-keyed table for the vertical-slices runbook; the optional `decisions-advisor` entry (Phase 44.4; classifier internal to the advisor); new: `docs/run-book/` vertical-slices and decisions runbook templates, the project-kind record (API or multi-user, desktop or CLI), fixture projects of each kind; docs: the skill's SKILL.md and references
**Success Criteria** (what must be TRUE):
  1. The generated block carries the top rules and the general never list, placed below the owner's hand-written sections with no collision, repetition or contradiction.
  2. The vertical-slices rule points to a runbook that names the lens skills per stage from the role-keyed table and defines what "visible at the end of phase 1" means for a UI and for an API.
  3. The generated top rules carry the same design rule as ai-kit's AGENTS.md, with its line pointing to a decisions runbook, pinned by a test on a fixture project.
  4. A fixture pins the asking and writing rules in the block. Ask only for a locked-decision ambiguity, a package or security gate or a human-eyes call. Otherwise verify, decide and report. A CLI reviewer handles objective checks. Say what each item is and who uses it, and lead package questions with purpose and alternatives. Name items in plain words, never by letter-number codes outside history files. Define terms once and capture owner open questions in the todo list or backlog in plain words. Write trade-offs as headers and pros and cons bullets, never a markdown pipe table. The skill's own report leads each finding with its plain title.
  5. A fixture pins the run rules and never list in the block. A permissive run has no waiting endings and keeps doing independent work. `decisions-advisor` is the sole advisory entry and is called when available for each gray area, proceed-anyway gate, revision conflict, checkpoint, review triage and ambiguous quota routing decision. The advisor may use the optional classifier only with authorization and never grants that authorization itself. Log each call and outcome in the run ledger and apply one cheap check before acting on usable advice. Independently verify, decide and record the rationale if the advisor is missing, unavailable or unsure. Never read or copy real credentials and use synthetic fixtures. Never execute config command strings and probe only known shapes. Scripts resolve the repo root and search hidden planning folders with `--hidden`. Text rules are pinned to their policy source by a test. This criterion specifies generated guidance, not downstream orchestration evidence.
  6. The block carries the test-run rules with their reasons (parallel by default to save time on large or slow suites, a commented exception set, CPU-share workers a setting may only lower) and requires concurrency tests on shared state for an API or multi-user fixture, while a desktop or CLI fixture gets them as optional. *(amended 2026-11-16, owner decision: the run rules for a slow suite also point to Phase 46's smart test selection (RULE-34): hooks run the tests that cover the diff, not the whole suite; this criterion keeps the parallel-run, exception-set and CPU-share text, and the audit finding for a full-suite hook in a slow project is Phase 46's)*
  7. Every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation.
  8. The generated top rules carry the recommended-option-first rule and the verify-host-limits-first rule.
  9. The generated block carries a language section: written artifacts in one language (English by default, a project may choose one, never mixed), memory files written in the same language with quoted owner words translated faithfully, the project's AGENTS.md outranking the agent's memory files, and the conversation language defaulting to English and changing only when the user asks, then staying until the user says otherwise. The audit flags a project AGENTS.md without that section, and a memory entry that contradicts it (labeled inferred, since the match is a phrase check), each pinned by a fixture test on synthetic files. *(added 2026-11-16, owner decision, RULE-33; the model text is the `English only, always` and `This file outranks memory files` bullets of ai-kit's own AGENTS.md)*

**Plans**: TBD

### Phase 46: Project rules, area runbooks

**Goal**: The rules skill writes working Makefile, CI, README and per-stack setup into a project, and ai-kit itself follows it.
**Depends on**: Phase 45.1
**Requirements**: RULE-05, RULE-07, RULE-08, RULE-09, RULE-16, RULE-25, RULE-34 *(RULE-34 added 2026-11-16, owner decision)*
**Code anchors**: `skills/ai-kit-project-rules/` Makefile, CI and stack parts (from `makefile_checker.py`, the cicd checker, `ai_kit_rules_common/stack_detect.py`, `stack_cache.py`); ai-kit's own `Makefile` (`setup-dev`, `setup-docker`, `setup-env` alias), `.gitlab-ci.yml` and its `include:` files, `AGENTS.md`; new: `docs/run-book/` area runbooks; new: Node stack runbook (pnpm) and testing runbook (parallel runner, exception set, CPU-share workers, concurrency template by project kind); ai-kit's `docker/local/README.md` moved to `docs/run-book/`; docs: README *(amended 2026-11-16, RULE-34: the in-repo reference to generalize is `tools/staged_mapper.py` (`decide`, `staged_paths`, `pushed_paths`, `outside_commits`, `--stats`) with `tools/run_unittest_parallel.py --staged` (`SHARED_MACHINERY`, `COMMIT_E2E_BUDGET_SECS`), both verified to exist on 2026-11-16; new: a smart test-selection section in the testing runbook, a per-stack dependency-graph builder, an audit rule for a full-suite hook and a delegation brief for a subagent that builds the mechanism)*
**Success Criteria** (what must be TRUE):
  1. Fresh Python and Node fixtures bootstrapped by the skill pass `make validate` and `make test`, with `setup-dev`, `setup-docker` (and `setup-env` as an alias), `validate-<category>` aliases only for categories with more than one tool under a cap, and recipes of three lines or fewer. *(amended 2026-11-03, 30 D-04: coupling — `setup-dev` installs the flow's missing tools through guarded steps (RULE-05 amended); ai-kit's own target already ships in Phase 30, FLOW-13)*
  2. The skill chains `crafting-effective-readmes` for the README, a diagram skill for README diagrams, and `agent-md-refactor` through a wrapper.
  3. Per-stack research is time-boxed and cached per category for the five known stacks, and the CI check follows GitLab `include:` files, so it sees ai-kit's include-built `.gitlab-ci.yml`.
  4. ai-kit's own AGENTS.md carries the generated block below the owner's sections, and each of ai-kit's own rule violations is fixed, covered by a rule change, or recorded as an owner decision; the block brings the session-wake rule, the cross-AI runner pointer (GSD-only rules only in GSD projects) and the general test-run and CPU-share rules. README, AGENTS.md and an ADR record the one-skill merge. The docker runbook lives under `docs/run-book/`. *(amended 2026-12-13, owner decision)*
  5. A fresh Node fixture gets `pnpm-lock.yaml`, while a project with another lockfile keeps it.
  6. The testing runbook configures parallel unit runs by default (integration and e2e where the stack allows) with a commented exception set and CPU-share workers a setting may only lower; an API or multi-user fixture gets a required concurrency test template on shared state, and a CLI fixture gets it as optional.
  7. Every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation.
  8. The testing runbook requires smart test selection in the pre-commit and pre-push hooks instead of a full suite: from the diff (the staged files at commit, the pushed range at push) it finds which source components changed (not documents), reads a dependency map to decide which tests must run, and runs only those; it falls back to the full run when the diff touches shared machinery or a file with no mapping, when the mapper fails or when its data is stale; a docs-only diff runs no tests beyond the doc checks; it reports its selectivity and the time saved. The audit flags a full-suite hook in a project whose suite is slow; where no such mechanism exists the skill requires one and asks a subagent to build it from a delegation brief carrying this contract and its fixture acceptance (a diff touching component A runs only A's tests and its dependents, a shared-machinery change runs everything, an unmapped file runs everything, a docs-only diff runs none); the brief includes the stack's graph building (Python import graph, JS or TS module graph, others as detected). *(added 2026-11-16, owner decision, RULE-34)* *(amended 2026-12-13, owner decision: the selection also covers architecture tests, a real end-to-end run and the CI jobs, reusing the suites the project already has rather than adding a second runner)*
  9. `make setup-dev` checks each `check-*` pre-commit hook the project declares and reports a hook it cannot run, without failing the target. *(added 2026-12-13, owner decision)*
  10. A container runbook exists only for a runtime whose capability was verified (Docker, Podman, Apple Container), and each runbook states that verified capability; an unverified runtime gets no runbook and no inferred steps. *(added 2026-12-13, owner decision)*

**Open question (for the phase researcher)**: how to enforce the test-run and concurrency rules (RULE-24, RULE-25), for example a planning-time check, a gate test or a plan-checker criterion; evaluate during planning.
**Plans**: TBD

### Phase 47: Project rules, development-loop playbooks and the quota decision

**Goal**: An agent knows what to do at each development-loop event because the rules skill's playbooks say so, starting from one pointer in AGENTS.md, and where the shared quota logic lives is decided before the quota playbook is written. Quota numbers come from the personal verified cap only. *(amended 2026-12-13, owner decision)*
**Depends on**: Phase 46, Phase 41 (the superpowers adapter calls the end-of-unit playbook)
**Requirements**: RULE-06, RULE-17, RULE-18, RULE-19, RULE-28, RULE-29, RULE-30, RULE-31, WAKE-03
**Code anchors**: new: playbooks under `skills/ai-kit-project-rules/`, git `post-checkout` hook writer, quota decision record, delegation brief header; end-of-plan call from `skills/ai-kit-spec-execute-superpowers/` (`SKILL.md`, `dispatch_injection.py`); brief builders that take the header: `ai_kit_spec/reviewer_dispatch.py` (`_reviewer_full_prompt`), `execute_dispatch.py` (`build_execute_guidance`), goal-prompt `gp_sections.py` (`rail_sections`); worktree gsd-tools check reusing `ai_kit_spec/gsd_tools.py` (`gsd_tools_candidates`, `local_gsd_core_roots`); `skills/ai-kit-session-wake/` (possible move into a playbook); docs: generated AGENTS.md block pointer, session-wake `SKILL.md`
**Success Criteria** (what must be TRUE):
  1. `git worktree add` on a fixture runs `setup-dev` through the git `post-checkout` hook the skill writes, and a fixture worktree that cannot run its project `gsd-tools` gets a message naming the install step.
  2. The end-of-plan playbook runs the gates and the commit folding, flags a stray untracked file, and flags a close-out count or verdict that differs from the current verdict and summary files; the superpowers adapter calls it at the end of a plan.
  3. Playbooks for session start, CI wait and the PR review loop (reusing an existing feedback skill first) exist and are reachable from the generated block's pointer.
  4. The delegation playbook time-boxes pieces to about 20-30 minutes with one verifiable result each, forbids extra spawned reviewers unless asked and says how to report running agents and shells; its brief header appears in every brief that spec-review, the superpowers adapter and goal-prompt generate.
  5. A recorded decision says where the shared quota logic lives (library, playbook or skill) for session-wake, the rules playbook and the runner; the quota playbook follows it, arms a wake at the reset before stopping, removes it when the run ends, and its pings give the local time, the running step and its start time. The cap it reads is the personal verified cap: an enterprise or API window is never inferred from it, and network or VPN recovery runs only when the owner opts in. *(amended 2026-12-13, owner decision)*
  6. After a seeded hook failure on a fixture, the playbook re-runs only the failed check's target before the next commit, never `make validate`, and the hook output names that target (RULE-28). *(added 2026-11-04)*
  7. On a fixture plan that starts a background process group, a container, a browser instance, a held lock and temporary files, plus an untracked, non-ignored scratch file in the working tree, the end-of-plan playbook lists each leftover against the start-of-unit snapshot with its owner and removal command, removes only what the run started, and reports the rest (RULE-29). *(added 2026-11-04)* *(amended 2026-11-07, Phase 32 close-out: under a host rule that forbids deleting outside `tmp/`, the playbook moves the run's own `/tmp` leftovers into the repository's `tmp/` instead of deleting them, and the per-plan scope script in plan rails, which deletes its run folder and zero-byte `uv-*.lock` files in `/tmp`, is replaced by this playbook)*
  8. Every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation.

**Plans**: TBD

### Phase 47.1: Project rules, lifecycle playbooks (INSERTED)

**Goal**: Requirement intake, audits, milestone close and worktree close each have a playbook, so no owner idea or rule is lost, no live check is asked for that the logs already answer, and no branch or open item is dropped at a close. A quota figure in any of these playbooks is the personal verified cap only. *(amended 2026-12-13, owner decision)*
**Depends on**: Phase 47, Phase 32.3 (shared secret scanner)
**Requirements**: RULE-20, RULE-21, RULE-22, RULE-23
**Code anchors**: new: intake, audit, milestone-close and worktree-closed playbooks under `skills/ai-kit-project-rules/`, a redacted transcript and log search step (home unknown until research), a branch classifier on `git merge-tree` and `git cherry`, a fixture repository with a rewritten branch; the shared secret scanner from Phase 32.3 *(amended 2026-11-13, 32.3 D-01/D-02: canonical `skills/ai-kit-spec-review/ai_kit_spec/secret_shapes.py`, with a byte-identical `secret_shapes.py` copy inside each skill that uses it, held equal by `tests/test_arch.py`; a new caller adds its own copy to the sanctioned list)*; the generated block's pointer from Phase 45.1; docs: the skill's SKILL.md, AGENTS.md Workflow (through RULE-09's block)
**Success Criteria** (what must be TRUE):
  1. The intake playbook, run on a fixture with a seeded earlier request, labels it (implemented, partly done, decided otherwise, deferred, lost or claimed but missing) before it becomes a requirement, and routes every owner idea to a requirement and every working rule to a flow agents read.
  2. The audit playbook closes a pending check from redacted transcripts and logs that hold the evidence, and asks for a live run only when they do not.
  3. The milestone-close playbook writes one inputs file of every open item by theme with size, dependencies and who acts, fails the close on an item that lives only in a review note, and moves planning folders dry run first with every reference repointed in one commit.
  4. The worktree-closed and milestone-close playbooks classify a fixture's branches by content, tag a branch that is not hash-merged before deleting it, and run the shared secret scanner and a home-path check before any push.
  5. Every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation.

**Plans**: TBD

### Phase 47.2: Goal-prompt learns rails from sessions (INSERTED)

*(inserted 2026-11-16 with the project-local `gsd-tools` verb `phase.insert 47`, then edited by hand: the verb writes only a stub entry, so the goal, requirement, anchors and criteria below are the owner-decided scope; `state.patch` was not run, so STATE.md's current-phase pointer is unchanged)*
**Goal**: `ai-kit-spec-goal-prompt` always emits two blocks: a `/goal` that points at a saved file, and the full instructions saved beside it. When the host supports it, a GSD autonomous block is optional. A host with neither gets the fallback. Learned rails still come from the current and previous session and stay out of AGENTS.md. *(amended 2026-12-13, owner decision)*
**Depends on**: Phase 45.1 (the generated block it deduplicates against), Phase 47.1 (the optional redacted transcript and log search step), Phase 32.4 (the goal-prompt length caps)
**Requirements**: FLOW-14 *(added 2026-11-16, owner decision)*
**Code anchors**: `skills/ai-kit-spec-goal-prompt/scripts/gp_sections.py` (`rail_sections`, which assembles the labeled sections; `stop_lines`; `LINE_CAP` 200 and the guard on `RULE_CAP` 60 rule lines and `INLINE_CAP` 7000 characters in `gp_render.py`), `scripts/goal_prompt.py` (`build_parser`, the entry for the new options), `tests/test_ai_kit_spec_goal_prompt_render.py`; the installed `lesson-learned` skill (an optional black box); the rails files a run used (for example `tmp/<run>/rails.md`); Phase 47.1's redacted transcript and log search step (home decided there); the generated block and AGENTS.md of the target project, read for the redundancy check; new: a candidate-rail collector and a redundancy filter in the goal-prompt scripts; docs: `skills/ai-kit-spec-goal-prompt/SKILL.md` and its `references/` *(all anchors verified to exist on 2026-11-16 except the new collector and filter; the `build_parser` options are not designed yet)*
**Success Criteria** (what must be TRUE):
  1. goal-prompt always writes two blocks: a `/goal` whose text points at a file, and a second block that saves the full instructions. A GSD autonomous block is optional and emitted only when the host supports it. A host that supports neither gets the fallback text and a test covers that host. Learned candidates still come from the current and previous session and from the rails applied in them, and a candidate redundant with the target project's AGENTS.md or generated block is dropped. *(amended 2026-12-13, owner decision)*
  2. The sources are (a) the installed `lesson-learned` skill chained as an optional black box over the session's commit range and the previous session's (it grounds a lesson in git commits, a branch diff or staged changes, never in a session transcript, which is why (b), (c) and (d) exist), (b) the rails files the runs used, (c) optionally Phase 47.1's redacted transcript and log search step for owner corrections, stops and quota cuts that never reach a commit, and (d) the session handoff and the project memory, each kept with its provenance. Whether (c) is included by default is the owner's call (the orchestrator recommends including it; needs owner confirmation). The transcript, handoff and memory sources run only through the redacting step, never copy raw text into a prompt or a log, and a memory entry is included only with its privacy label. *(amended 2026-12-13, owner decision)*
  3. Each proposed rail appears inside the generated prompt's rails section (the existing `RULES FOR EVERY PLAN` rule lines) labeled "learned" with its source, within the prompt's existing length caps (a line over `LINE_CAP`, more than `RULE_CAP` rule lines or a block over `INLINE_CAP` is cut by dropping the lowest-ranked learned rails, never by trimming a fixed rail); a learned rail is never written into AGENTS.md or the generated block by this skill.
  4. Without `lesson-learned` installed, or without Phase 47.1's step, the skill behaves as it does today for that source and says which source was missing; each absent path is covered by a test (the `lesson-learned` black box absent, the transcript step absent, both absent, and all present).
  5. Every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation.

**Plans**: TBD

### Phase 48: Host hooks, spikes and status

**Goal**: The owner can see which ai-kit hooks are on for each host, and the host-hook facts the event catalogue needs are recorded.
**Depends on**: Phase 47.1
**Requirements**: HOOK-01, HOOK-04, HOOK-05, HOOK-06
*(amended 2026-12-13, owner decision: a quota or usage figure this phase records is the personal verified cap only; an enterprise or API window is never inferred from it, and network or VPN recovery runs only when the owner opts in)*
**Code anchors**: `tools/setup.py` (`HOOK_REGISTRY`, `HOOK_IDS`, `hook_rows`, CLI parser in `main` for new `hooks status`, `Paths` `cursor_hooks`, `wire_hook_cursor`); `tools/hooks/` (`README.md`, `pi/`, `opencode/`); new: spike records; docs: `tools/hooks/README.md`, README hooks section
**Success Criteria** (what must be TRUE):
  1. The spike results are recorded: reset time in Claude's stop-failure event, pi's briefing, opencode child sessions, codex trust under `codex exec`, copilot running `.claude` hooks, background rewake (the owner runs any spike that needs an interactive login).
  2. `setup.py hooks status` on this machine shows which ai-kit hooks are on for each host.
  3. Cursor user hooks use `$HOME/.cursor/hooks.json`, independent of `CURSOR_CONFIG_DIR` and `XDG_CONFIG_HOME`; CLI config retains its separate override precedence. A scratch-home test covers the split, and legacy `cursor-agent` subagents remain manually linked per file into project `.cursor/agents`. Source: [Cursor hooks docs](https://cursor.com/docs/hooks) and [subagents docs](https://cursor.com/docs/subagents) (redirecting current docs); installed Cursor CLI 2026.11.13-eacade1 release-code inspection.
  4. The guard spike is recorded per host: which command shapes still stop the flow and why (`cd` first, including into the project folder, then chains, pipes, heredocs and subshells), whether a hook's `ask` prompts under `bypassPermissions` on Claude, and how each guard action compares in stopped-flow count, plus the equivalent (or its absence) on opencode, pi and Cursor.

**Plans**: TBD

### Phase 49: Host hooks, dispatcher and session hooks

**Goal**: One dispatcher hook per host decides at fire time what to run, so switching a hook never rewrites a host config, and session hooks adapt to worktrees.
**Coupling (2026-11-03, from Phase 29's spec)**: the owner wants the commit-folding policy (Phase 29, carried by the Phase 47 playbook) to reach any environment where ai-kit's advisory hook is installed; whether the dispatcher reminds of it at commit or push time is this phase's discuss to decide.
**Coupling (2026-11-04, owner request)**: the dispatcher advises at a failed git hook which single target re-runs the failed check (RULE-28), and at a session or subagent stop it advises the leftover-resource check of RULE-29; advice only, never a block. These advisories and the folding reminder ship to every project where ai-kit's hooks are installed, and the folding reminder says the fold runs without asking (amended 2026-11-04, owner).
**Depends on**: Phase 48
**Requirements**: HOOK-02, HOOK-03, HOOK-07
*(amended 2026-12-13, owner decision: a quota or usage figure this phase records is the personal verified cap only; an enterprise or API window is never inferred from it, and network or VPN recovery runs only when the owner opts in)*
**Code anchors**: new: one dispatcher per host in `tools/hooks/` and an event catalogue; `tools/setup.py` (`wire_claude_rows`, `wire_hook_cursor`, `apply_hook_selection`, `wire_hook_rows`); `tools/hooks/claude_session_start.py`, `cursor_session_start.py`, `precompact_core.py`, `claude_precompact.py`; the wizard hooks card from Phase 30.1; layered settings from the Phase 33 design; docs: `tools/hooks/README.md` *(amended 2026-11-13, 33 D-03, D-20: the hook switches live in the `[hooks]` section of `config.toml`, project over user per key, read through Phase 33's layered TOML reader; `tools/` copies it, since tools import no skill)* *(re-confirmed 2026-11-14 by the rewritten 33 CONTEXT, D-03 and D-22)*
**Success Criteria** (what must be TRUE):
  1. Switching a hook on or off changes layered ai-kit settings only; a test shows the host config bytes unchanged, and the dispatcher reads the new state the next time it fires.
  2. The dispatcher reports its launch mode (direct, herdr, subagent, subprocess); a hook advises and never blocks, printing one line naming the playbook to load, and agentless events such as the git hook run only commands from an opt-in list.
  3. Session hooks give indexing advice in a new worktree or checkout naming only installed tools; doc paths are install-relative and reach the model context as well as the user line, tested from a scratch `XDG_DATA_HOME/ai-kit` install; compaction metrics record window size and compaction duration, with inferred numbers flagged.
  4. With the complex-command guard on, a heredoc, a subshell, a `cd` or a chain of three or more segments gets the action HOOK-06's comparison picked (by default the one that stops the flow least), and a denial tells the agent why and what to do instead (drop the `cd`, use absolute paths, write a script under `tmp/`, or split the call); `cmd | head` and `a && b` pass; switching the guard off changes ai-kit settings only.

**Plans**: TBD

### Phase 50: The 5-hour wake grid and limit capture

**Goal**: Wakes are armed on the 5-hour grid and just before a session runs out, built where Phase 47's quota decision put the shared logic, and the next real usage limit is captured.
**Depends on**: Phase 49
**Requirements**: WAKE-01, WAKE-02, WAKE-06
*(amended 2026-12-13, owner decision: the grid and the captured limit use the personal verified cap only; an enterprise or API window is never inferred from it, and network or VPN recovery runs only when the owner opts in)*
**Code anchors**: `skills/ai-kit-session-wake/ai_kit_session_wake/arm.py` (`arm`, `_refresh_arm`), `state.py`, `hosts.py`; status-line payload readers `tools/claude_payload.py`, `tools/claude_segments.py` (`util_rate_window_seconds`, rate-limit window); stop-failure hook `tools/hooks/claude_session_wake.py`; new: opt-in capture hook; docs: session-wake `SKILL.md` and references
**Success Criteria** (what must be TRUE):
  1. From a status-line payload fixture, a wake is armed on the 5-hour grid from the first detected window (for example 01:01, then every 5 hours, capped at 7 days) and is visible in the wake status; the code sits where Phase 47's quota decision says; two sessions arming the same grid slot at once leave exactly one wake (concurrent arm test).
  2. A wake is armed just before a session is known to run out.
  3. An opt-in capture hook records the field names and a redacted payload of a usage-limit event (tested with a fake; the real capture happens at the next real Claude limit).
  4. Every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation.

**Plans**: TBD

### Phase 51: Trustworthy notices and macOS

**Goal**: Desktop notices are checked and readable, and macOS either works through launchd or refuses clearly.
**Depends on**: Phase 50
**Requirements**: WAKE-04, WAKE-05
*(amended 2026-12-13, owner decision: a quota or usage figure this phase records is the personal verified cap only; an enterprise or API window is never inferred from it, and network or VPN recovery runs only when the owner opts in)*
**Code anchors**: `skills/ai-kit-session-wake/ai_kit_session_wake/fire.py` (`notify`), `units.py` (`render_timer`, `render_service`, `systemd_available`); new: launchd units or refusal, fake notifiers in tests; docs: session-wake `SKILL.md`
**Success Criteria** (what must be TRUE):
  1. Desktop notices check paths before firing, say what was checked, show the host, a short session id, the reason and the journal command long enough to read, and are tested with fake notifiers; a missing session store gets its own text, and a failed notice never fails the wake.
  2. On macOS the wake and notice work through launchd, or arming refuses with a clear "unsupported" message; macOS behaviour stays labeled unverified until the owner runs it on a Mac.
  3. Every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation.

**Plans**: TBD

### Phase 52: Script ownership and a committed dist

**Goal**: Every script belongs to the skill or tool that uses it, and a committed `dist/` holds what each skill ships.
**Depends on**: Phase 47.1 (the seven rules skills are gone and every playbook exists before dist vendors anything), Phase 47.2 (the goal-prompt blocks exist before dist vendors that skill), Phase 51 *(amended 2026-12-13, owner decision)*
**Requirements**: DIST-01, DIST-03, DIST-05, ARCH-01, ARCH-02, DIST-09
*(DIST-09 was added and DIST-01 and DIST-03 amended 2026-11-07 from the owner's decisions on `.planning/research/2026-11-07-skill-distribution-today.md`.)*
**Code anchors**: orphan list in `.planning/research/2026-11-02-next-milestone/13-orphaned-scripts.md` (for example `ai_kit_spec/cross_ai_catalog.py`); stale jev scratchpad `.planning/docs/system-one-decision-skill/scratchpad/`; new: `dist/skills/<name>/`, dist build script and drift check, group or vendor rule for `skills/_shared/`; `tests/test_arch.py` (`TestArchNonVacuity`) extended to whole-tree layering rules; JSONC scanner and atomic writer copies in `tools/config_doctor_readers.py` (`strip_jsonc_comments`, `read_json_checked`), `tools/config_doctor_appliers.py` (`atomic_write_json`, `atomic_write_text`), `tools/setup.py` (`_jsonc_reader`, `_atomic_write_json`), other copies unknown until research; AGENTS.md Architecture and Testing (the 999.3 mentions), PROJECT.md Out of Scope; docs: README
**Success Criteria** (what must be TRUE):
  1. An orphan check lists no script outside the skill or tool that uses it; the stale jev scratchpad is deleted with its plan and review history kept as research, and dead functions are removed.
  2. A committed `dist/skills/<name>/` is generated from `skills/` without evals and tests, and a rebuild-and-diff check fails on drift. *(amended 2026-11-07, owner decision, DIST-01: a public `npx skills add castocolina/ai-kit` installs from `dist/skills`, through a README route or a manifest, and a test or recorded dry run shows no `evals/` folder reaches the target)*
  3. A copy install of each skill into a scratch home works, with code-sharing skills installed as a group or vendored. *(amended 2026-11-07, owner decision, DIST-03: for `ai_kit_spec` the choice follows a spike that copy-installs its callers both ways)*
  4. A whole-tree layering test over `tools/` and `skills/` fails on a cross-layer import, a non-vacuity check proves each rule catches its violation, and AGENTS.md and PROJECT.md point to it instead of backlog 999.3.
  5. The JSONC scanner and the atomic JSON writer each have one shared implementation that survives copy installs, and a test fails on a new copy.
  6. Every hook script setup links from the clone that reaches into `ai-kit-session-wake` ships with its skill or vendors the shared code, and a test fails on a hook that imports from another skill's folder (DIST-09). *(added 2026-11-07)*

**Plans**: TBD

### Phase 53: Install through npx skills and the README

**Goal**: Setup syncs the selected hosts from `dist/` through `npx skills`, and the README documents both install routes.
**Depends on**: Phase 52
**Requirements**: DIST-02, DIST-04, DIST-06, DIST-07, DIST-08
*(DIST-08 was added and DIST-02 and DIST-04 amended 2026-11-07 from the owner's decisions on `.planning/research/2026-11-07-skill-distribution-today.md`.)*
**Code anchors**: `tools/setup.py` install path (`link_one`, `installed_links`, `stale_link_candidates`, `prune_stale`, `_pi_entries`, `cmd_install`, `cmd_install_headless`); `tools/install.sh` (`main`); the wizard commit path (`WizardApp._run_commit`); new: pinned `npx skills add` call with dry run; `tools/setup.py` (`sync_pi_links`, `_headless_link_skills`) for duplicate-free host skill lists; a config-doctor duplicate-skill row; AGENTS.md Architecture (ai-kit installs only its own skills); docs: README install section
**Success Criteria** (what must be TRUE):
  1. Setup shows a dry run, then syncs each selected host headless with one pinned `npx skills add ... -a <host> -g --copy -y` call, passes the CLI's output through, and removes only ai-kit's own links (scratch-home test; the install on this machine runs with the owner's consent); existing ai-kit symlinks migrate to copies, and ai-kit copies of removed or renamed skills are removed with other skills untouched. *(amended 2026-11-07, owner decision, DIST-02: the one-line `curl ... | bash` installer still fetches the repo, then copies each selected host's skills from `<clone>/dist/skills`; the README and the installer's help say so)*
  2. The README documents install as a plugin and through `npx skills`. *(amended 2026-11-07, owner decision, DIST-04: the same work fixes the README install line that omits pi and `.claude-plugin/plugin.json`'s description that still says the installer symlinks)*
  3. The wizard's skills card commits through the same `npx skills` sync, confirmed by a run of the wizard under `uv run` with a scratch HOME.
  4. After sync, each host lists every skill once and pi keeps its own list beside codex's shared `~/.agents/skills` (scratch-home test; the config doctor reports duplicates on this machine).
  5. AGENTS.md states that ai-kit installs only its own skills, and an installer test fails when setup writes a skill ai-kit does not own.
  6. Re-running the installer or setup re-syncs every host it installed, and a drift report names each host copy that differs from `dist/skills`, shown in a scratch home with an edited copy (DIST-08). *(added 2026-11-07)*

**Plans**: TBD
**UI hint**: yes

### Phase 54: Owner-attended live checks and consent items

**Goal**: The items that need the owner, a live host or consent are done and recorded.
**Depends on**: Phase 53, Phase 51 *(amended 2026-12-13, owner decision)*
**Requirements**: JEV-04, JEV-05, FEAT-02, FEAT-03, FEAT-04, FEAT-05, DEF-05
**Code anchors**: `cursor-agents/` and new per-file linking in `tools/setup.py`; jev marker block through the `_atomic_write_json`-style writers (target files unknown until research); `skills/jev-fast-decision/scripts/jev_review.py` image and box builders; live-check records; `.planning/todos/pending/`, git tags, `.planning/WINDOWS.md`; owner-attended live-check records; the two archived June branches against the split status line (`tools/claude_segments.py`; external segment providers unknown until research); docs: jev `SKILL.md`, README Cursor agents
**Success Criteria** (what must be TRUE):
  1. The pinned Cursor subagents link per file into a project's `.cursor/agents` with a `--skills`-style selection, never overwrite a non-ai-kit file and remove only ai-kit's links; docs say where and why not `~/.cursor/agents`; Cursor's explore-subagent model knob is checked; the owner confirms one run as non-fast in the Cursor usage dashboard.
  2. The agent-run live checks (real wake resume, wake during a GSD prompt, pointer form, native-execution and done-when wording, quota-checked task, chain without a decision backend, pi model-name grammar, background permission mode, launch-and-wait for opencode and pi, large-roadmap detection) run with herdr and a scratch home, and each result is recorded.
  3. With the owner's consent, a short jev marker block reaches the four global instruction files through ai-kit's atomic writers. *(amended 2026-11-03, 30 spec: through the marked-block editor Phase 30 builds for FLOW-12)*
  4. After a TypeSafe spike with a key and consent, jev answers image and bounding-box questions; a named caller judges a delivered screen against a mockup, the request limits are recorded as live facts, and the Laya cell is re-checked. *(amended 2026-11-07, owner decision, JEV-05: the Laya re-check covers laya 0.4.27's image support and whether its server exposes it over HTTP)*
  5. Housekeeping is done: the six delivered v1.3 todos are closed, the two unneeded tags dropped, the stale archived wording decided, Windows ledger entry 7 waived, and the v1.3 tag pushed with the owner's consent; the remaining archive tags are kept or dropped by recorded decision.
  6. The owner-attended live checks are recorded (the next real Claude limit's payload, output channel and resume behaviour; reboot survival of the wake and notices; the Cursor status line after login; the Phase 21.2 PreCompact delivery; the Phase 21.3 hook matrix on opencode; optionally pi steering), each flipping or keeping its unverified label. *(amended 2026-11-03, 30.1 D-20: plus whether `env.PLAYWRIGHT_MCP_EXECUTABLE_PATH` reaches the Playwright plugin's MCP process and whether a headed launch through the flatpak Chrome wrapper works)*
  7. A recorded owner decision ports or drops each of the two June ideas; a port lands on the split status line with tests.
  8. Every SKILL.md this phase adds or materially changes meets the judge bar (JDG-04): new-shape evals and tests, no critical or high finding or grade B or better, no regression beyond judge variation.

**Plans**: TBD

## Progress

**Execution Order:** 28 → 29 → 29.1 → 30 → 30.1 → 30.2 → 31 → 32 → 32.1 → 32.2 → 32.3 → 32.4 → 33 → ... → 38 → 38.1 → 39 → 39.1 → 39.2 → ... → 44.2 → 44.3 → 44.4 → 45 → 45.1 → 46 → 47 → 47.1 → 47.2 → 48 → ... → 51 → 52 (also after 47.2 and 51) → 53 → 54 (also after 51)

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 28. Fast, environment-proof gates | 9/9 | Complete    | 2026-11-04 |
| 29. Logical-commit folding and the shared jev ladder | 16/16 | Complete    | 2026-11-04 |
| 29.1. Stacked phase branches, chained PRs and the merge chain | 6/6 | Complete    | 2026-11-05 |
| 30. Phase-boundary index refresh and code-exploration rules | 7/7 | Complete    | 2026-11-06 |
| 30.1. Setup wizard, component cards and host status-line panes | 6/6 | Complete    | 2026-11-06 |
| 30.2. Cursor status-line parity | 5/5 | Complete    | 2026-11-06 |
| 31. Removals and small defects | 6/6 | Complete    | 2026-11-06 |
| 32. Re-judge baseline | 9/9 | Complete    | 2026-11-07 |
| 32.1. Batch 1, general small skills | 9/9 | Complete    | 2026-11-08 |
| 32.2. Batch 2, spec review family | 5/5 | Complete    | 2026-11-13 |
| 32.3. Batch 3, execution and session skills | 5/5 | Complete    | 2026-11-13 |
| 32.4. Batch 4, planning skills and the closing report | 9/9 | Complete    | 2026-11-13 |
| 32.5. codebase-memory-mcp replaces codegraph | 10/10 | Complete    | 2026-11-14 |
| 33. One config design | 12/12 | Complete    | 2026-11-15 |
| 34. jev backends by host and Laya calibration | 10/10 | Complete    | 2026-11-16 |
| 35. Model discovery and catalog | 28/28 | Complete    | 2026-11-20 |
| 36. spec-config as the hub | 29/29 | Complete    | 2026-11-21 |
| 37. Shared runner options and session ids | 26/26 | Complete    | 2026-11-21 |
| 38. Runner hardening and run safety | 27/27 | Complete    | 2026-11-22 |
| 38.1. Runner error classification and retry policy | 14/14 | Complete    | 2026-11-23 |
| 39. Lane capability blocks and lens skills | 19/19 | Complete    | 2026-11-23 |
| 40. Resilient review sized by jev | 13/13 | Complete    | 2026-11-25 |
| 41. Superpowers adapter refactor with spec-config handoff | 14/14 | Complete    | 2026-11-26 |
| 42. Code review after execution and jev-picked executors | 12/12 | Complete    | 2026-11-27 |
| 43. curated-config reads docs at the installed tag | 11/11 | Complete    | 2026-11-28 |
| 44. curated-config writes the agreed settings | 11/11 | Complete    | 2026-11-29 |
| 44.1. jev falls back to the host advisor on low confidence | 7/7 | Complete    | 2026-11-30 |
| 44.2. worked skills reach grade A | 11/12 | In progress | - |
| 44.3. Worktree startup, trust the prior close | 0/1 | In progress | - |
| 44.4. decisions-advisor replaces jev-fast-decision | 0/2 | In progress | - |
| 45. Project rules, one skill and AGENTS.md only | 0/TBD | Not started | - |
| 45.1. Project rules, generated top rules and never list | 0/TBD | Not started | - |
| 46. Project rules, area runbooks | 0/TBD | Not started | - |
| 47. Project rules, development-loop playbooks and the quota decision | 0/TBD | Not started | - |
| 47.1. Project rules, lifecycle playbooks | 0/TBD | Not started | - |
| 47.2. Goal-prompt learns rails from sessions | 0/TBD | Not started | - |
| 48. Host hooks, spikes and status | 0/TBD | Not started | - |
| 49. Host hooks, dispatcher and session hooks | 0/TBD | Not started | - |
| 50. The 5-hour wake grid and limit capture | 0/TBD | Not started | - |
| 51. Trustworthy notices and macOS | 0/TBD | Not started | - |
| 52. Script ownership and a committed dist | 0/TBD | Not started | - |
| 53. Install through npx skills and the README | 0/TBD | Not started | - |
| 54. Owner-attended live checks and consent items | 0/TBD | Not started | - |

## Backlog

Open entries only. An entry a v2.0 requirement absorbs moves to **Absorbed into v2.0 phases**
(moved there 2026-11-07: 999.2, 999.5, 999.7 to 999.17 and 999.19), with the requirement and phase
that track it. 999.6 stays open (secondary runtime); 999.20 (Claude extra-usage segment) was added
2026-11-07, 999.21 (runner temp directories) at the Phase 32 close-out, and 999.22 (headless installer agents) at the
32.1 discuss, 999.23 (the checklist's open judge notes) at the 32.2 close-out, and 999.24 (whether codebase-memory-mcp makes graphify redundant) at the 32.5 plan; 999.26 and 999.27 (two CLI checks behind skill-text limits) came from loop 39.1 round 3 on 2026-11-24; 999.30 to 999.33 (fold push stderr, `--checkpoint` with `--phase`, record re-sync after an outside push, glob-reached doc scans at commit) came from the phase 39.1 ship on 2026-11-24; 999.34 (checkpoint and cascade publish a lower unit's unpushed commits) came from the phase 39.2 code-review fixes on 2026-11-24. 999.36 (the resume spike per host) came from the owner's skip of the phase 42 spike on 2026-11-27. The Playwright MCP Chrome path row in 999.1 is
the FEAT-06 owner decision; the whole-tree layering suite once named 999.3 is ARCH-01 (Phase 52).
Finished entries move to **Done** at the end of this section, with the date and what delivered them.

### Phase 999.6: Codex interactive TUI confirmation (secondary runtime) (BACKLOG)

**Goal:** [Captured for future planning] Run `20-INTERACTIVE-CODEX.md` from a real codex TUI
session to confirm EVAL-04 (codex session env signal, smoke, snapshot) beyond the headless
`codex exec` evidence in `20-SMOKE-CODEX.md`, then promote or rename the "live-verified (Phase 20)
… TUI confirmation pending" labels in `detection.py`. Deferred 2026-10-18 by owner decision: the
primary runtimes are claude, opencode and pi; codex and cursor are secondary (their models remain
usable as reviewers and executors). The headless evidence and the pending label stay as they are.
**Requirements:** EVAL-04
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.20: Claude extra-usage segment, if Claude Code exposes the data (BACKLOG)

**Goal:** [Captured for future planning] Research whether Claude Code passes extra-usage (paid
overage) data to a status line command, from its documented status-line input and a captured real
payload. Only if it does, add a Claude status-line segment that matches Cursor's extra-spend alert
(WIZ-04: the amount in bold red once spend reaches the limit, with an on/off toggle in the wizard).
If it does not, record the finding and build nothing. Added 2026-11-07 by owner decision, from the
open note in `.planning/todos/pending/2026-11-06-low-risk-review-and-judge-notes-from-phases-28-31.md`.
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.22: The headless installer links agents, not only skills (BACKLOG)

**Goal:** [Captured for future planning] `tools/setup.py install --headless` links skills only: `--skills`
reaches `apply_additive_skills` and the pi sync, and no headless flag selects the `agents/` (or `commands/`)
category, so a fresh machine installed headless never gets `~/.claude/agents/ai-kit-judge.md`, the native judge
substitute the judge loop falls back to; only the wizard links it. README.md's install section ("symlinks every
skill, command, and agent into `~/.claude/`", and the `ai-kit-judge` row "Linked to
`~/.claude/agents/ai-kit-judge.md`") reads as if every install does. A headless install links the selected agents
(and commands, when any exist) beside the skills, with the same additive, foreign-link-safe and dry-run rules, and
the README says which install paths link which categories; a scratch-HOME test shows the agent linked by a headless
run. No DIST requirement covers it (DIST-02 syncs skills through `npx skills`, which installs no agents), so whichever
phase settles agent install under copy installs (likely Phase 53) takes it. Found 2026-11-07 at the Phase 32
close-out (scratch-HOME install check) and recorded at the 32.1 discuss (32.1 D-02).
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.24: Does codebase-memory-mcp's document graph make graphify redundant? (BACKLOG)

**Goal:** [Captured for future planning] codebase-memory-mcp (Phase 32.5) indexes Markdown sections with doc-to-code `MENTIONS` edges, which overlaps graphify's role as GSD's document-discovery graph (FLOW-06). Compare the two on this repository: which planning and document questions each answers (GSD's `/gsd-graphify` queries and the unit brief's document mentions), build and refresh time, index size, and what GSD's agents read from `.planning/graphs/`; then record whether graphify can be retired, kept for GSD only, or kept as is. This entry retires nothing: a retirement becomes its own phase with the owner's decision. `.cbmignore` keeps `.planning/` out of codebase-memory-mcp's index, so the comparison indexes planning documents in a scratch copy and never edits the committed `.cbmignore`. Added 2026-11-14 at the Phase 32.5 plan (32.5 D-08 and R7; jev advisory: keep and evaluate, choice 0.91).
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.25: Free-tier fallback lanes beyond opencode (BACKLOG)

**Goal:** [Captured for future planning] A free opencode lane has a usage limit it shares across its free models (Phase 38.1's blocked-until record and Phase 36's different-pool fallback handle it), so a free lane needs a fallback from another pool, and the runner supports no free route except opencode's today. Evaluate and, when it pays, add free-tier lanes from other providers, named by the owner as the first two to check: OpenRouter's free models (documented limits: 20 requests per minute, 50 requests per day with under 10 credits ever bought and 1000 per day with at least 10, HTTP 429 with `X-RateLimit-Reset` in milliseconds since the epoch and a `Retry-After` header, and a readable counter at `GET /api/v1/key`) and Gemini's free tier (per-model limits listed on the provider's rate-limit page, daily quota reset at midnight Pacific time, error `429 RESOURCE_EXHAUSTED`; whether free-tier prompts may be used by the vendor was not checked and must be before any code is sent). For each, record: which runtime reaches it (a host the runner already has, or a new row through `--argv-file`), the machine-readable reset it gives (it feeds the same blocked-until record instead of a 24-hour default), its data-use statement (Phase 36's confirmation applies), and the pool key it takes, with every figure labeled verified or reported with its read date. A route that needs a new runner formula, a live probe or a key becomes its own phase with the owner's decision; this entry adds no lane. Source and labels: `.planning/research/2026-11-16-opencode-free-models.md` (section 4, read 2026-11-16; other vendors such as Groq, Cloudflare and Mistral were not researched there). Added 2026-11-16 (owner decision, free-lane pool study).
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.26: The trust walk checks the trusted digest, not only the preview lines (BACKLOG)

**Goal:** [Captured for future planning] `trust-local --show` prints the canonical trust digest that `trust-local` will record (both roles, every field the digest covers), and `trust-local` accepts that digest back (for example `--expect-digest <sha256>`) and records nothing when the file's current canonical bytes give another digest, printing the new preview instead. The ai-kit-spec-config trust walk (`references/trust-flow.md` step 7) then passes the shown digest instead of comparing preview lines, so a change to a field the preview does not print (an execute entry that shares a review entry's key, for example) can no longer be trusted unseen between the preview and the trusting call. A scratch-HOME test changes such a field between the two calls and shows the refusal. Found 2026-11-24 in loop 39.1 round 3 (referee-one D8-3); the skill text states the current limit until then.
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.27: probe-quota checks a consent fingerprint of what it spawns (BACKLOG)

**Goal:** [Captured for future planning] The `--check-only` write-risk consent covers exactly the invocations `probe-quota` then runs: the preview prints a fingerprint of each listed lane's resolved argv and its inputs (custom-command placeholders filled from other lane fields included), and `probe-quota` accepts it back (for example `--expect-fingerprint`) and aborts before any spawn when the roster it resolves gives another fingerprint. `references/check-only.md` then passes the fingerprint instead of re-running the snippet and comparing key, runtime, model and command. A scratch-HOME test with a fake CLI changes a placeholder field between the preview and the probe and shows the abort with no spawn. Found 2026-11-24 in loop 39.1 round 3 (referee-one D8-5); the skill text states the current limit until then.
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.28: Fold checkpoints keep whole commit titles and keep a plan's paired files together (BACKLOG)

**Goal:** [Captured for future planning] A GSD fold checkpoint names each folded commit with a complete subject line (the commit subject of the plan's own commits or a shortened title the namer rewrites, never a task name cut with `...`), and the rules grouping never splits one original commit across two folded commits when that leaves an intermediate commit that fails the project's own checks (phase 39.1 plan 11: the template-13 bump and the re-rendered live runner copy landed in two folded commits, so the first pairs template 13 with live copy 12 and fails `make check-dogfood`). A fold test over a fixture plan shows whole titles and keeps a commit's files in one folded commit; a reword path for already-folded titles is part of the flow, so a branch never needs a hand rebase. Found 2026-11-24 in the phase 39.1 run (eleven truncated titles on the unit branch).
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.29: A read-only subcommand prints the --check-only probe set (BACKLOG)

**Goal:** [Captured for future planning] `ai-kit-spec.py` gains a read-only subcommand (for example `probe-keys --cwd <project root> --role both`) that prints the keys `probe-quota` would spawn for, each with its runtime, model, command and custom flag, from the same resolve and route calls `probe-quota` makes, with no model call and no write. `skills/ai-kit-spec-config/references/check-only.md` then calls it instead of its inline `python3 -c` snippet, which imports the module's private helpers (`_probe_lanes`, `_route_reviewers`) and breaks on a rename there. A test runs the subcommand on a scratch roster and compares its list with the keys a faked `probe-quota` run spawns. Found 2026-11-24 in loop 39.1.1 round 3 (referee-two D6-1); the reference states the current limit until then.
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.30: A failed fold push reports git's whole refusal, not its last line (BACKLOG)

**Goal:** [Captured for future planning] When `git push` fails inside the fold flow, the `push_failed` report carries every line of git's stderr that explains the refusal (the remote's `remote:` lines and git's own error lines, secrets redacted by the existing redaction helper, capped at a fixed number of lines), not only the last line (`flow_git.py` keeps `first[-1]` for the atomic push and for the branch delete). In the 39.1 ship (2026-11-24) GitHub refused four pushes with GH007 (the push would publish a private e-mail address); each report showed only git's last line, so the cause stayed hidden until a hand push captured the full stderr. A fixture test with a fake remote hook that prints a multi-line refusal shows the refusal lines in the report and a planted token redacted. Found 2026-11-24 in the phase 39.1 ship.
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.31: `fold.py checkpoint --phase` refuses a `--checkpoint` it would ignore (BACKLOG)

**Goal:** [Captured for future planning] `fold.py checkpoint` with an adapter selector (`--phase`, `--plan`) either honours `--checkpoint FILE|-` the way `--unit` and `--unit-id` do, or refuses it with `bad_value` and a message that names the selector that does take a checkpoint file; it never silently folds the adapter's own selection while a given `--checkpoint` is ignored. In the 39.1 ship (2026-11-24) `checkpoint --phase 39.1 --final --checkpoint <file>` folded only the adapter's plan selection and ignored the file, so the tail had to be re-folded with `--unit-id`. A fold test passes `--phase` with `--checkpoint` and shows the chosen behaviour (fold of the file, or the refusal with nothing rewritten). Found 2026-11-24 in the phase 39.1 ship.
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.32: The fold flow re-syncs its record after a push made outside it (BACKLOG)

**Goal:** [Captured for future planning] A read-only check (for example a `fold.py show --all` column or a `guard` note) reports every unit whose recorded `pushed` tip or `parent_tip` differs from the remote head and the parent's tip, and one flow command (for example `fold.py sync-record --unit-id <id>` or a `restack`/`checkpoint` step) updates the record to the remote heads after an owner-approved push made outside the flow, through `write_record`, only when the remote head is a descendant-or-equal of the local branch tip, and never moves a branch. In the 39.1 ship (2026-11-24) an owner-approved hand push of eight units left the record's `pushed` fields stale, and they were set by a one-off script with a backup. A fixture test pushes outside the flow and shows the report, then the re-sync, with branches unmoved and the record equal to the remote. Found 2026-11-24 in the phase 39.1 ship.
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.33: The commit-stage test selection reaches doc scans that read skill files through a glob (BACKLOG)

**Goal:** [Captured for future planning] The staged-test mapper (`tools/staged_mapper.py`) selects, at commit, a test module that reaches a staged file only through a glob (for example `skills/*/SKILL.md` or `skills/*/references/*.md`), so a wording change in a skill file runs the doc scans that read it before push. Today this is a documented known limit (AGENTS.md Testing: such a test runs only at push). In the 39.1 ship (2026-11-24) `tests.test_config_callers` failed at push on SKILL.md and reference wording that the commit hook had passed, which cost a push round. The mapper resolves each test module's glob literals against the staged paths (or a declared glob list per module) and `python3 tools/staged_mapper.py --stats` reports the change in selectivity; a mapper test stages a skill file and shows the glob-reaching module selected. Found 2026-11-24 in the phase 39.1 ship.
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.34: A consented checkpoint never publishes a lower unit's unpushed commits (BACKLOG)

**Goal:** [Captured for future planning] Phase 39.2 made `start`'s catch-up keep an upper unit pending while an open unit below it is not pushed at its local tip, and stopped a restack from making a first push. `fold.py checkpoint` with push consent still pushes an upper unit's folded tip while the unit below holds plain, unfolded commits, so those commits reach the remote inside the upper branch; the cascade does the same when a middle unit is folded and the units above it are pushed. The 39.2 SPEC kept checkpoint behaviour out of scope. The checkpoint and the cascade apply the catch-up rule (hold the push, keep the tip pending, report the unit below that holds it), a fixture test with consent on shows the remote unchanged, and `references/unit-contract.md` states the rule once for all three paths. Found 2026-11-24 in the phase 39.2 code-review fixes (reading only, not run).
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.35: ai-kit-spec-config reaches grade A with the stricter judge (BACKLOG)

**Goal:** [Captured for future planning] The owner's central skill ai-kit-spec-config meets the AGENTS.md judge bar but not the owner's grade-A target: loop 41.1 (2026-11-26) scored it B 86.4 from referee-one and A 92.8 from referee-three, after a no-loss trim (6,295 to 5,126 body words, 418 to 256 lines) and two fixed high findings. The owner accepted B for phase 41. A later phase resolves referee-one's six medium findings of loop 41.1 without losing behaviour (body size; the trust preview; check-only eval fixtures; the catalog return path; the free-lane pool check; the pool claim wording; verdicts under `.planning/judge/verdicts/41.1/ai-kit-spec-config/`), considers renaming Steps 2.3 to 2.8 together with the tests that anchor them, and runs a judge loop on referee-one and referee-three until both give A or the three-round rule ends it.
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.36: The consent-gated resume spike verifies resume labels per host (BACKLOG)

**Goal:** [Captured for future planning] Run the consent-gated resume spike per installed host with the owner's chosen authentication (a scratch HOME has no host login, so the owner picks how each host authenticates), recording per host whether a session id can be obtained and a headless resume answers on it (version, date, result and a verified or unverified label), then flip only the verified runner session labels (template version bump and live re-render), so the lane transport chooser can offer a resumed session for those hosts. Claude and copilot carry no version in the runtimes snapshot and stay unverified until it records one. Skipped by the owner on 2026-11-27 in phase 42, which ships the chooser with every resume label unverified.
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.37: Merge the v1 `ensure-project` subcommand into the curated-config v2 flow (BACKLOG)

**Goal:** [Captured for future planning] Fold what the v1 `ensure-project` subcommand does into the curated-config v2 flow (inventory, recommend, plan edits, apply); the merge may land with the v1 entry point kept. Removing the entry point needs a new explicit owner `remove` decision recorded in `tests/fixtures/curated_config_v2/v1_decisions.json`, and that change also updates the CLI, `references/v1-path.md`, its callers and its tests. The owner decided merge on 2026-11-28 after the recorded run in `.planning/phases/43-curated-config-reads-docs-at-the-installed-tag/43-V1-RUN.md`.
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.38: Merge the v1 `apply-profile` subcommand into the curated-config v2 flow (BACKLOG)

**Goal:** [Captured for future planning] Fold what the v1 `apply-profile` subcommand does into the curated-config v2 flow (inventory, recommend, plan edits, apply); the merge may land with the v1 entry point kept. Removing the entry point needs a new explicit owner `remove` decision recorded in `tests/fixtures/curated_config_v2/v1_decisions.json`, and that change also updates the CLI, `references/v1-path.md`, its callers and its tests. The owner decided merge on 2026-11-28 after the recorded run in `.planning/phases/43-curated-config-reads-docs-at-the-installed-tag/43-V1-RUN.md`.
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.39: Merge the v1 `apply-critical-agents` subcommand into the curated-config v2 flow (BACKLOG)

**Goal:** [Captured for future planning] Fold what the v1 `apply-critical-agents` subcommand does into the curated-config v2 flow (inventory, recommend, plan edits, apply); the merge may land with the v1 entry point kept. Removing the entry point needs a new explicit owner `remove` decision recorded in `tests/fixtures/curated_config_v2/v1_decisions.json`, and that change also updates the CLI, `references/v1-path.md`, its callers and its tests. The owner decided merge on 2026-11-28 after the recorded run in `.planning/phases/43-curated-config-reads-docs-at-the-installed-tag/43-V1-RUN.md`.
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.40: Merge the v1 `detect-execution-candidate` subcommand into the curated-config v2 flow (BACKLOG)

**Goal:** [Captured for future planning] Fold what the v1 `detect-execution-candidate` subcommand does into the curated-config v2 flow (inventory, recommend, plan edits, apply); the merge may land with the v1 entry point kept. Removing the entry point needs a new explicit owner `remove` decision recorded in `tests/fixtures/curated_config_v2/v1_decisions.json`, and that change also updates the CLI, `references/v1-path.md`, its callers and its tests. The owner decided merge on 2026-11-28 after the recorded run in `.planning/phases/43-curated-config-reads-docs-at-the-installed-tag/43-V1-RUN.md`.
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.41: Merge the v1 `apply-execution` subcommand into the curated-config v2 flow (BACKLOG)

**Goal:** [Captured for future planning] Fold what the v1 `apply-execution` subcommand does into the curated-config v2 flow (inventory, recommend, plan edits, apply); the merge may land with the v1 entry point kept. Removing the entry point needs a new explicit owner `remove` decision recorded in `tests/fixtures/curated_config_v2/v1_decisions.json`, and that change also updates the CLI, `references/v1-path.md`, its callers and its tests. The owner decided merge on 2026-11-28 after the recorded run in `.planning/phases/43-curated-config-reads-docs-at-the-installed-tag/43-V1-RUN.md`.
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.42: Merge the v1 `detect-review-candidate` subcommand into the curated-config v2 flow (BACKLOG)

**Goal:** [Captured for future planning] Fold what the v1 `detect-review-candidate` subcommand does into the curated-config v2 flow (inventory, recommend, plan edits, apply); the merge may land with the v1 entry point kept. Removing the entry point needs a new explicit owner `remove` decision recorded in `tests/fixtures/curated_config_v2/v1_decisions.json`, and that change also updates the CLI, `references/v1-path.md`, its callers and its tests. The owner decided merge on 2026-11-28 after the recorded run in `.planning/phases/43-curated-config-reads-docs-at-the-installed-tag/43-V1-RUN.md`.
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.43: Merge the v1 `apply-review` subcommand into the curated-config v2 flow (BACKLOG)

**Goal:** [Captured for future planning] Fold what the v1 `apply-review` subcommand does into the curated-config v2 flow (inventory, recommend, plan edits, apply); the merge may land with the v1 entry point kept. Removing the entry point needs a new explicit owner `remove` decision recorded in `tests/fixtures/curated_config_v2/v1_decisions.json`, and that change also updates the CLI, `references/v1-path.md`, its callers and its tests. The owner decided merge on 2026-11-28 after the recorded run in `.planning/phases/43-curated-config-reads-docs-at-the-installed-tag/43-V1-RUN.md`.
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.44: Merge the v1 `detect-claude-md-path` subcommand into the curated-config v2 flow (BACKLOG)

**Goal:** [Captured for future planning] Fold what the v1 `detect-claude-md-path` subcommand does into the curated-config v2 flow (inventory, recommend, plan edits, apply); the merge may land with the v1 entry point kept. Removing the entry point needs a new explicit owner `remove` decision recorded in `tests/fixtures/curated_config_v2/v1_decisions.json`, and that change also updates the CLI, `references/v1-path.md`, its callers and its tests. The owner decided merge on 2026-11-28 after the recorded run in `.planning/phases/43-curated-config-reads-docs-at-the-installed-tag/43-V1-RUN.md`.
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.45: Merge the v1 `apply-claude-md-path` subcommand into the curated-config v2 flow (BACKLOG)

**Goal:** [Captured for future planning] Fold what the v1 `apply-claude-md-path` subcommand does into the curated-config v2 flow (inventory, recommend, plan edits, apply); the merge may land with the v1 entry point kept. Removing the entry point needs a new explicit owner `remove` decision recorded in `tests/fixtures/curated_config_v2/v1_decisions.json`, and that change also updates the CLI, `references/v1-path.md`, its callers and its tests. The owner decided merge on 2026-11-28 after the recorded run in `.planning/phases/43-curated-config-reads-docs-at-the-installed-tag/43-V1-RUN.md`.
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.46: Merge the v1 `detect-frontend` subcommand into the curated-config v2 flow (BACKLOG)

**Goal:** [Captured for future planning] Fold what the v1 `detect-frontend` subcommand does into the curated-config v2 flow (inventory, recommend, plan edits, apply); the merge may land with the v1 entry point kept. Removing the entry point needs a new explicit owner `remove` decision recorded in `tests/fixtures/curated_config_v2/v1_decisions.json`, and that change also updates the CLI, `references/v1-path.md`, its callers and its tests. The owner decided merge on 2026-11-28 after the recorded run in `.planning/phases/43-curated-config-reads-docs-at-the-installed-tag/43-V1-RUN.md`.
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.47: Merge the v1 `apply-workflow-defaults` subcommand into the curated-config v2 flow (BACKLOG)

**Goal:** [Captured for future planning] Fold what the v1 `apply-workflow-defaults` subcommand does into the curated-config v2 flow (inventory, recommend, plan edits, apply); the merge may land with the v1 entry point kept. Removing the entry point needs a new explicit owner `remove` decision recorded in `tests/fixtures/curated_config_v2/v1_decisions.json`, and that change also updates the CLI, `references/v1-path.md`, its callers and its tests. The owner decided merge on 2026-11-28 after the recorded run in `.planning/phases/43-curated-config-reads-docs-at-the-installed-tag/43-V1-RUN.md`.
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.50: The update check's `decided_by` for an empty range matches its reference (BACKLOG)

**Goal:** [Captured for future planning] `references/docs-and-cascade.md` says `decided_by` is `default` when jev labelled no entry, but `gsd-docs` prints `null` when the range holds no entries; align the reference and the code (one of them) with a test. Seen by the phase 43 verifier (2026-11-28, Info).
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.52: Tests cannot reach the real jev client by accident (BACKLOG)

**Goal:** [Captured for future planning] jev's lookup finds the checkout's own `skills/jev-fast-decision` first, so a future curated-config CLI test that forgets `no_jev` or `--offline` would start the real jev client against a live backend. Add a runner-baseline guard (an env or path stub the tripwire checks) with a non-vacuity test. Seen by the phase 44 code review (2026-11-29, lead 11).
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.53: curated-config resolves the root config path in one place (BACKLOG)

**Goal:** [Captured for future planning] `inventory.project_config_path` is the shared rule, but the root config path is still built by hand at `inventory.py` (two sites) and `followups.py`, and the "is this the root config" comparison is written in both apply and inventory. Route them through the shared helper; keep the two readers' different behaviour (allowed keys versus every key). Seen by the phase 44 fix chunk (2026-11-29).
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.58: Eval executors show the advisor listing as visible text, or the eval reads it another way (BACKLOG)

**Goal:** [Captured for future planning] In the phase 44.1 evals the Claude Code subagent executors never wrote the low-item listing as visible message text before the host-advisor call (three runs; reasoning blocks are redacted in the record), so the clause was graded human verification. Find a harness design that can observe it (or confirm a live-session result), and fold the owner's 44.1 UAT answer into the jev evals. Phase 44.1 UAT item 1 (2026-11-30).
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.59: The phase 42 and 44.1 judged skills reach grade A (BACKLOG)

**Goal:** [Captured for future planning] ai-kit-spec-execute-superpowers (loop 42, B 84.0), jev-fast-decision (loop 44.1 r2, B 87.2), ai-kit-gsd-spec-discuss, ai-kit-spec-goal-prompt and ai-kit-commit-fold (loop 44.1 r3, B 85.6) met the AGENTS.md bar at grade B; the run's target was A and the owner closed the run at B (2026-11-30). Run a judge loop per skill on the open medium findings of their last rounds, moving detail into references where a SKILL.md sits at its cap. spec-config and curated-config have their own entries (999.35, 999.55).
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.60: curated-config binds the real apply to the approved dry run in code (BACKLOG)

**Goal:** [Captured for future planning] Today the agent compares a second dry run with the approved rows by eye, `apply` replaces an existing `cross-ai.mjs.new` without checking it, a created config's own built-in keys (gsd-core 1.22.0: `plan_review.source_grounding_authority`) are removed with no row, and an `effort_sync` row's `<local-gsd-tools>` placeholder is fingerprinted before it resolves. Give `apply --dry-run` a fingerprint of its rows, `config_path`, artifacts and the active and `.new` runner digests, have `apply --expect-fingerprint` refuse on any difference, predict a new config's removals by running `config-new-project` in a scratch project, and let `followups --approve` take the installer alone and re-list. Raised by the loop 44.2 judges (round 2, referee-one D8-1 and D8-4, native D6-1; 2026-12-01).
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.61: superpowers execute transport records are scoped per task (BACKLOG)

**Goal:** [Captured for future planning] The plan's lane-transport record keys an execute lane as `execute:<index>:<key>`, which names no task, so once a runtime's session label reads verified, task 2's first dispatch on the same lane would resume task 1's session, against the fresh implementer per task of the superpowers adapter's Step 3. Scope execute transport records to the task (in `lane_transport.py`, shared with ai-kit-spec-review, or by refusing a `resume` on a `dispatch-task --report-mode write` call, which only a task's first dispatch and the code-review fix use), keep same-task quota replay and fix-round reuse, and add a two-task test with a verified resume showing task 2's first dispatch carries no task 1 session id. Latent today: every runtime's session label in `cross-ai.mjs` reads unverified. Raised by loop 44.2 round 3 referee-one D8-2 of ai-kit-spec-execute-superpowers (phase 44.2 close-out, 2026-12-02).
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.62: ai-kit-cross-ai reaches grade A (BACKLOG)

**Goal:** [Captured for future planning] Loop 44.2 closed at its three-round cap below A: native Opus high A 96.8, referee-one B 89.6; its three round-3 highs were fixed after the round (5515b5b, r3 fixes.md). Run a loop with referee-one and referee-three (D-13) on the open findings: verify a result's substance before merging, a prompt digest and state context for a delayed replay, the stub scheduler against "confirms the printed next run", pi `MISSING` in the partial preview, the States section and the CronCreate branches as a numbered list, and the pinned hard-tier paragraph and supervision flag table (999.64). Fix in `cross-ai.mjs`, with its self-test shards and the dogfood re-render, the runner behaviours plan 44.2-08 documented instead: the stopped-lane record keyed on the working directory's real path, the fix-round baseline key cut at the prompt's last blank-line `<` block, and a `--print-argv` preview echoing a session id it ignored (phase 44.2 close-out, 2026-12-02).
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.63: ai-kit-spec-review reaches grade A (BACKLOG)

**Goal:** [Captured for future planning] Loop 44.2 closed at its three-round cap below A: referee-one B 88.8 and referee-three B 88.0 in round 3 (the native Opus high seat gave A 90.4 and A 95.2 in rounds 1 and 2); its four round-3 highs were fixed after the round (da48c1e, r3 fixes.md), with the managed-MCP refusal of `--strict-mcp-config` left in the check-live form. Check that fact against Claude Code's managed-MCP page, then run a loop on the open findings: the pinned dispatch block (999.64), a learned profile's native routes before verification, fallback owner items that are not persisted, the gsd-reviews eval without a ROADMAP.md, the restated pair rule, merging with three or more lanes, Step 1 as a checklist, a Gotchas list, near-miss trigger queries and `CACHE_DIR` through `cache-path` (phase 44.2 close-out, 2026-12-02).
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.64: Location-pin tests may read a skill's references (BACKLOG)

**Goal:** [Captured for future planning] Text tests pin sentences to SKILL.md by location (`test_cross_ai_skill_text`, `test_cross_ai_settings_text`, `test_ai_kit_spec_superpowers`, `test_flow_docs`, the spec-review text modules, curated-config's subcommand-table and router_backed tests, jev's call clause), so every "move detail to a reference" fix both judges asked for in phase 44.2 failed a test (the refutation plants of plans 03 and 06 to 09) and the D5 dimension could not rise. Ask the owner whether such a pin may read the skill's references: no owner words decide it yet, though the owner twice approved "detail into references, pins kept" (the phase 41 trim answer and D-12). On a yes, retarget each pin to the reference that keeps its sentence, with the needle unchanged and a non-vacuity check (phase 44.2 close-out, 2026-12-02).
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.65: spec-review's side of the fixer and checklist contracts (BACKLOG)

**Goal:** [Captured for future planning] Four partner-side items left by the phase 44.2 pre-audits, each a change in ai-kit-spec-review's own files with a test and a re-judge: `references/apply-findings.md` narrows `<DOC_PATHS>` to the path a finding's Location leads with, so a Cross-Document Consistency finding's handler can miss its second document (fixer pre-audit A4); the per-route report copies findings without their severity headings, which the fixer now reads as HIGH (A5); `references/reviewer-prompts.md` does not tell a subprocess reviewer that it runs headless (checklist pre-audit A11); and the stage-gap check applies kiro.md's Requirements-First `lifecycle_order` to every Kiro spec, while the reviewer side handles Design-First since 3e96923 (phase 44.2 close-out, 2026-12-02).
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.66: Framework detection gives one precedence in the router and the checklist (BACKLOG)

**Goal:** [Captured for future planning] `skills/ai-kit-spec-execute/detect_framework.py` lets GSD win a tie that the checklist's `references/doc-paths.md` gives superpowers (checklist pre-audit A10, plan 44.2-11). Pick one precedence, make the router and the checklist's reference agree, and pin it with a test on a repository holding both markers (phase 44.2 close-out, 2026-12-02).
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Phase 999.67: The checklist's duplicate eval fixtures go (BACKLOG)

**Goal:** [Captured for future planning] `skills/ai-kit-spec-review-checklist/evals/fixtures/` holds byte-identical copies of four `evals/files/` inputs that no eval uses (`evals/test-scenarios.md` says so); referee-three flagged them in loop 39.1 and loop 44.2 rounds 1 and 2. The local rule forbids deleting outside `tmp/` without the owner, so ask, then delete the folder (or wire it into an eval) and keep the eval shape test green (phase 44.2 close-out, 2026-12-02).
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

### Absorbed into v2.0 phases

Each entry below is now a v2.0 requirement of a planned phase, which tracks it from here; it is not delivered yet. It moves to Done when its phase ships.

#### Phase 999.2: Cursor hooks path ignores CURSOR_CONFIG_DIR (ABSORBED 2026-11-07)

**Goal:** [Captured for future planning] `tools/setup.py`'s single `Paths.cursor_dir`
(`CURSOR_CONFIG_DIR` or `~/.cursor`) is used for Cursor hook wiring, but the Cursor CLI
(2026.10.01 bundle) always reads user hooks from `~/.cursor/hooks.json` and ignores both
`CURSOR_CONFIG_DIR` and `XDG_CONFIG_HOME`. When `CURSOR_CONFIG_DIR` is set, ai-kit writes hooks
where the CLI never looks. Resolve the hooks path separately from the config dir (Phase 23 D-21
adds the config-dir resolver for the status line), re-verify against current Cursor docs, and
check Phase 21's `cursor-agents` destination against the same split. Found by the Phase 23
assumptions analysis, 2026-10-14.
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)
**Absorbed by:** HOOK-04 (Phase 48).

#### Phase 999.7: Cursor project-level subagent linking (ABSORBED 2026-11-07)

**Goal:** [Captured for future planning] ai-kit's pinned Cursor subagents (`cursor-agents/`,
shipped by Phase 21) reach the cursor CLI: they are linked per file into a project's
`.cursor/agents`, the only subagent root the CLI reads (Phase 21 D-01 spike, 2026-10-18), and a
live delegation shows each pinned model. Success criteria when promoted: (1) a tested ai-kit path
links `cursor-agents/*.md` per file (never a directory) into a chosen project's `.cursor/agents`,
mirrors `--skills` selection (`all|name1,name2`, unknown name exits 1 naming it), never overwrites
a non-ai-kit file and removes only its own links; (2) a headless delegation from a cursor parent
shows each pinned model in the Task call, and the user confirms one run as non-fast in the Cursor
usage dashboard; (3) docs say where the agents are linked and why `~/.cursor/agents` is not used.
Inputs: `21-SPIKE-D01.md`, 21-CONTEXT D-02..D-05. Moved out of the inserted Phase 21.1 on
2026-10-18 by owner decision (cursor is a secondary runtime; Phase 21 documents manual linking).
**Requirements:** AGT-02
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)
**Absorbed by:** FEAT-02 (Phase 54).

#### Phase 999.8: Jev image and box questions (ABSORBED 2026-11-07)

**Goal:** [Captured for future planning] The `jev-fast-decision` client builds image questions
(one image, and several compared) and `box` questions on every backend whose 21.1 capability
matrix cell is `verified-live` or `documented`, so a flow can ask Jev to judge a UI state against
a reference screenshot. Success criteria when promoted: (1) a spike against TypeSafe direct (key
and consent present) records the request shape, size limits (PNG/JPEG, 280-1568 px, 16 MiB per
file, 32 MiB per request) and the danger-zone header as live facts; (2) stub-tested request
builders for images and `box`, gated by the matrix; (3) the Laya and Zen cells are re-checked.
Deferred 2026-10-18 from Phase 21.1 (D-21): no in-scope caller sends images, and no TypeSafe key
or consent was available to verify the shapes live.
**Requirements:** (none yet)
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)
**Absorbed by:** JEV-05 (Phase 54).

#### Phase 999.9: jev-fast-decision backend detection and selection by host (ABSORBED 2026-11-07)

**Goal:** [Captured for future planning; rewritten 2026-10-24 from "drop the OpenCode Zen backend"
after the owner's follow-up] The client picks a backend through explicit, host-aware detection
instead of a fixed Laya -> TypeSafe -> Zen ladder:
1. **Laya first:** the default Laya URL lives in ai-kit's config `.toml` as a knob (default
   `http://127.0.0.1:8010`). The client probes `/health` there. The first time no Laya answers, it
   asks the user once whether a Laya instance exists (and where) and stores the answer in the knob.
2. **TypeSafe second:** the key is resolved from the environment (`TYPESAFE_API_KEY`). If it is
   missing, the client tells the user it must be in the env, or that the user can pass it or save
   it in ai-kit's `.toml` (owner option). The transitional file fallback is backlog 999.10.
3. **OpenCode Zen third, only where it is legitimate:**
   - The free `jev-*-free` model is used only when the host harness IS opencode and an OpenCode
     Zen provider is configured. It never runs under OpenCode Go or any other host.
   - Under pi, Zen (non-free) may be used through the owner's linked subscription.
   - Under Claude Code or Cursor, Zen is used only with an explicit token and URL.
   - Otherwise the Zen rung is skipped with a reason.

Owner note (2026-10-24): undecided whether to keep Zen at all, which is why it is gated, not
deleted. **Current state (verified 2026-10-24, before this work):** the Laya URL is hard-coded
with env overrides (no `.toml` knob, no first-run question). The Zen rung exists with free-tier
first and has no host/provider gating. `consent grant opencode` exists. Success criteria when
promoted: (1) detection table per host (claude, cursor, pi, opencode) with tests on synthetic
configs; (2) the free model is never selected outside opencode-with-Zen; (3) the `.toml` knob and
first-run question are covered by tests in a scratch HOME; (4) the skill-judge gate passes with
the owner's judge set.
**Requirements:** (none yet)
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)
**Absorbed by:** JEV-01 (Phase 34).

#### Phase 999.10: TypeSafe key sources, the transitional ~/.mycreds fallback and env inheritance (ABSORBED 2026-11-07)

**Goal:** [Captured for future planning; updated 2026-10-24] The TypeSafe key normally comes from
the environment (`TYPESAFE_API_KEY`, sourced by the owner's shell from `~/.mycreds`, 0600).
**Done on the v1.3 branch (9d9c181, not yet merged to main at capture time):**
- the client reads `~/.mycreds` as a transitional fallback (line parse, no `source`, no export to
  children, 0600 enforced);
- `--probe` reports `key_source` and an ordered `key_expected` list without values.

**Still open:**
- (a) make `~/.mycreds` strictly the last source (it currently sits before `state`);
- (b) document env inheritance: a long-lived terminal multiplexer server (herdr, observed
  2026-10-24) keeps the environment it started with, so panes it spawns lack a newly sourced
  variable until that server restarts, while a new Konsole/Kitty tab has it — no machine reboot
  needed;
- (c) remove the fallback once agents inherit the env;
- (d) the `.toml` storage option from 999.9 step 2, if the owner keeps it.

Success criteria when promoted: (a)-(c) done with tests on synthetic files; the probe names the
missing source and the inheritance hint without printing any value.
**Requirements:** (none yet)
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)
**Absorbed by:** JEV-01 (Phase 34); the v1.3 part was delivered in v1.3.

#### Phase 999.11: ai-kit-gsd-spec-discuss polish after the Phase 24 close-out (ABSORBED 2026-11-07)

**Goal:** [Captured for future planning] Resolve the Important findings left at the Phase 24
skill-judge r3 PASS (`24-SKILL-JUDGE.md`, digest 7fc3f03ffb2fb714): a forced local answer that
matches no decision-table row; "one commit per phase" vs the spec workflow's own commit; analyzer
start while the same phase's CONTEXT is written; `state.record-session` on an early stop; trigger
keywords late in the description; the agent's action on `no_client`/`incompatible_client`.
Success criteria when promoted: each fixed with a pinned doc-contract test, and the owner's judge
set (native Opus + my-referee-one + my-referee-two) scores no Important.
**Requirements:** (none yet)
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)
**Absorbed by:** DEF-04 (Phase 32.4).

#### Phase 999.14: Install ai-kit skills as real copies through the skills CLI, synced across hosts (ABSORBED 2026-11-07)

**Priority:** major. This is the next feature to implement after v1.3.
**Goal:** [Captured for future planning] The setup installs each ai-kit skill into a host as a
symlink. Replace that with real (non-symlink) installs done through the existing `skills` CLI
(`npx --yes skills add <owner/repo or local path> --yes`; the exact subcommands, flags, target-host
selectors and non-interactive behavior are unverified and must be checked live before planning).
The same layer must install, remove and sync the skills in each supported host: pi, cursor,
copilot, codex, opencode and claude. Open: how a local path is copied instead of linked; how
sync detects drift (a removed skill, a changed `SKILL.md`, a renamed directory); how it migrates
existing symlinks without touching unrelated user skills; and how it relates to `tools/setup.py`
atomic writes and backups, the dry-run-first rule, and the scratch-HOME rule for tests and e2e.
**Requirements:** (none yet)
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)
**Absorbed by:** DIST-02 (Phase 53).

#### Phase 999.15: A cross-AI chain skill for execute and review runs (ABSORBED 2026-11-07)

**Priority:** major. It builds on the todo "Unify the review/execute lane TOML".
**Goal:** [Captured for future planning] Turn the xai execute/review scripts used in v1.3 into a
portable Agent Skill (suggested name `ai-kit-cross-ai-chain`, beside the single-call
`ai-kit-cross-ai`) that bundles the script as an asset and carries the calling convention:
an explicit `--role execute|review` with per-role rails, confinement, timeouts and done
criteria; run in the background and wait for the notification; read the AIKIT-XAI status line;
the retry ladder (same-session resume x3, then a new session x3; never switch harness, provider
or model); coverage gates behind verify (tasks versus tagged commits, early exit, SUMMARY
admissions, forbidden-file diff); a start-of-chain tree baseline and a run lock; an append-only
run ledger; an informational-versus-blocking Issues taxonomy; a classifier for execute results
(done, partial, another round) and for review results (severity fit by problem kind, test tier,
reproducibility, end-user reach, MVP versus production; converge, continue or escalate). Runtime,
model, effort, timeout and polling rate are decided, not hard-coded, optionally through the
decision system behind the TOML knob (never a hard dependency). Evidence, incident catalogue and
the ten ranked recommendations: `.planning/phases/999.15-cross-ai-chain-skill-for-execute-and-review-runs/999.15-LESSONS.md`.
**Requirements:** (none yet)
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)
**Absorbed by:** RUN-01 (Phase 37), RUN-07 and RUN-08 (Phase 38), EXE-07 (Phase 42); no new skill.

#### Phase 999.16: Evaluate one event-keyed playbook skill for the ai-kit-project-rules-* family (ABSORBED 2026-11-07)

**Priority:** major. Decide it together with the todo "Refactor execute-gsd and rules-agents (SJ-1, SJ-3)".
**Goal:** [Captured for future planning] Owner request (2026-10-30): evaluate whether the rules should
become a single skill with several event-keyed playbooks or runbooks, so AGENTS.md is not
overloaded and the agent knows what to do in each case. The events: a new project (create
Makefiles, pre-commit hooks, tests, verifications); a new worktree is created; a plan or phase
finishes in open-gsd; a worktree is closed; a subagent is delegated; quota errors appear.
**Problem:** AGENTS.md carries too many workflow rules. The family today is seven sibling checkers
(agents, makefile, precommit, arch, docker, cicd, plus `ai-kit-project-rules-all` as the wrapper),
and skill-judge kept finding new detail in the big skills (Phase 26: execute-gsd and
rules-agents were accepted as-is and deferred).
**First step (mandatory):** a feasibility check against the already confirmed architecture, before
anything is built. Questions: is one skill with event-keyed runbooks better than the siblings (what
does it gain and lose for routing, skill-judge size, host portability); what would the trigger be
for each event on each host (a skill description, a hook, a manual call; claude, opencode and pi
are primary, codex and cursor secondary); how does it relate to `ai-kit-session-wake` (quota
events) and the execute skills (`ai-kit-spec-execute-gsd`, `ai-kit-spec-execute-superpowers`: phase
finish, subagent delegation). Nothing is built before this check; its result may be to keep the
siblings.
**Requirements:** (none yet)
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)
**Absorbed by:** RULE-01 (Phase 45).

#### Phase 999.17: Lite or strong executor choice through jev-fast-decision (ABSORBED 2026-11-07)

**Priority:** major. Depends on the todo "Refactor execute-gsd and rules-agents (SJ-1, SJ-3)" (same skills, resume paths).
**Goal:** [Captured for future planning] Let the executor of a plan be chosen between a lighter
local combo (`my-coding-lite`), `my-coding`, or a model the user names explicitly, in
`ai-kit-spec-execute` and its `-gsd` and `-superpowers` adapters, deciding by asking the
`jev-fast-decision` skill; and let `ai-kit-spec-review` adapt the writing-plans instructions to a
lighter executor (`EXECUTOR_PROFILE=lite`). Requested by the llm-env project.
**Hard rule (owner):** `jev-fast-decision` is a black box. ai-kit text says only: ask that skill,
follow its own `SKILL.md`, the answer is advisory, and `needs_fallback` or no answer means the
rule-based default decides. No text about how it picks local versus remote, consent, TypeSafe,
environment variables or probes; the call line is re-read from the jev skill's own `SKILL.md`
when built, never copied.
**Reference input (not to be applied blindly):** six patches against the old main (f669709), an
implementation plan and a JEV-NOTES file listing the jev wording to strip, kept in the llm-env
project (its `tmp/ai-kit-lite-executor-patches` folder and
`docs/superpowers/plans/2026-10-30-ai-kit-lite-executor-routing.md`).
**Timing:** after the v1.3 milestone is merged to main (the patches must be re-made against the
new main); build it on the refactored execute-gsd and execute-superpowers resume paths (see the
SJ-1/SJ-2/SJ-3 refactor todo).
**Gates:** skill-judge with the current percent-based judge (needs `README.md` and `evals/` in
each changed skill), arch and unit tests, and a GSD-first waiver note recorded by the owner.
**Requirements:** (none yet)
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)
**Absorbed by:** JEV-06 (Phase 29, delivered: the shared ladder) and EXE-03 (Phase 42, the executor choice).

#### Phase 999.19: Remove the frozen cross-skill reference allowlist (ABSORBED 2026-11-07)

**Goal:** [Captured for future planning] Remove every reference in `tests/test_arch.py`
`CROSS_SKILL_ALLOWLIST` until both that dict and its frozen set `_CROSS_SKILL_FROZEN` are empty. The
20 keys at the close of Phase 29 are: the `ai_kit_spec` imports and `sys.path` shims of
ai-kit-gsd-curated-config, ai-kit-session-wake, ai-kit-spec-execute-gsd and
ai-kit-spec-execute-superpowers into ai-kit-spec-review; goal-prompt's `WAKE_CLI` and `SPEC_CLI` in
`gp_host.py`; and the session-wake path join in `tools/hooks/claude_session_wake.py`. Each is
replaced by the installed-skill lookup, or by vendoring that survives copy installs (DIST-03), and
its key is deleted from both sets. Found by Phase 29's structural rule (ruling 2, 2026-11-04).
**Requirements:** DIST-03
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)
**Absorbed by:** DIST-03 (Phase 52); RMV-01 (Phase 31) already shrank the allowlist.

### Done

#### Phase 999.55: ai-kit-gsd-curated-config reaches grade A (DONE 2026-12-01)

**Goal:** [Captured for future planning] Loop 44 closed at its three-round cap at grade B (84.0 to 86.4); SKILL.md sits at 484 of its 485-line cap. Take the open medium findings: a shorter body with detail in references, a runner-only route, the description's wording, near-miss trigger queries, eval fixtures, an offline path for a supplied inventory, and dated sources for vendor claims. Also decide the dry-run gap for a created config (apply's reconcile unsets a managed key such as `plan_review.source_grounding_authority`; Step 4 now offers `ensure-project` first). Loop 44 records, 2026-11-29.
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

**Delivered by:** Phase 44.2 plan 06 (2026-12-01): loop 44.2 round 3 graded ai-kit-gsd-curated-config A from both judges (referee-one A 91.2, native Opus high A 92.0; records b27f896), the owner's D-11 stop. Delivered by 3bae8bb (every open loop-44 finding), 85fd3f8 (the D-09 pre-audit), 99caf90 and e5b08c7 (round 1 and 2 findings), and a1147c9 (the two round-3 highs, r3 fixes.md). The dry-run gap for a created config moved to 999.60.

#### Phase 999.49: curated-config says what to do when cross-AI review is on but no review lane is proposed (DONE 2026-12-01)

**Goal:** [Captured for future planning] When the owner turns `plan:cross-ai.review` on and `recommend` proposes no review lane (for example an empty model catalog), SKILL.md Step 3 gives no rule: the phase 43 eval executor added one lane by hand through `plan-set` and told the owner rigorous wants two. State the behaviour (offer the installed candidates, name the gap, or refuse) and pin it. Seen by the phase 43 eval grader (2026-11-28).
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

**Delivered by:** Phase 44.2 plan 06, 3bae8bb (2026-12-01): `references/writes.md` "Cross-AI review with no lane proposed" states the rule in `recommend.py`'s own words (never add a lane yourself), pinned by `test_reference_routes_review_on_with_no_lane`; re-judged in loop 44.2 (A in round 3).

#### Phase 999.51: curated-config's classify offer names Step 0's consent condition (DONE 2026-12-01)

**Goal:** [Captured for future planning] The `classify_offer` note text (`skill_wiring.CLASSIFY_TEXT`) and the `references/writes.md` sentence on it name `classify-skills` without saying it sends each unsorted skill's name and redacted description to jev only after Step 0's yes; SKILL.md Step 0 carries the rule. Make the note and the reference say the same, with a pin. Left open by the phase 44 judge loop (2026-11-29).
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

**Delivered by:** Phase 44.2 plan 06, 3bae8bb (2026-12-01): `skill_wiring.CLASSIFY_TEXT` and the `references/writes.md` sentence say that with jev `classify-skills` sends each unsorted skill's name and redacted description to jev, so it runs only after Step 0's yes; goldens regenerated, pinned in `tests/test_curated_config_skills.py`.

#### Phase 999.54: curated-config's rigorous cross-AI eval follows the Step 1 network rule (DONE 2026-12-01)

**Goal:** [Captured for future planning] `skills/ai-kit-gsd-curated-config/evals/01-claude-rigorous-cross-ai.md` has the user decline the network reads and then expects `inventory` to run, which Step 1 now forbids after a decline. Reword the case (or its expectation) so it matches the skill, and re-judge the skill. Judge finding D7-2 (medium), loop 44 round 3 (2026-11-29).
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

**Delivered by:** Phase 44.2 plan 06, 3bae8bb (2026-12-01): eval 01's prompt declines only the docs network reads and allows `inventory`, its expectation matches Step 1, and the execution yes is scripted; the skill was re-judged in loop 44.2 (A in round 3).

#### Phase 999.56: jev's edge-old-copy eval supplies the item it asks about (DONE 2026-12-01)

**Goal:** [Captured for future planning] `skills/jev-fast-decision/evals/evals.json` `edge-old-copy` asks whether "the fold-plan item" is a real bug, but its `files` list is empty, so an agent has nothing to decide; the phase 44.1 eval harness had to add a facts line naming an item. Give the case a small file or inline item text, and re-judge the skill. Seen in the phase 44.1 evals (2026-11-30).
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

**Delivered by:** Phase 44.2 plan 02, efab139 (2026-12-01): `edge-old-copy` names `evals/files/fold-plan-item.md` in its prompt and `files`; jev-fast-decision was re-judged in loop 44.2 (three rounds, B 88.8 and A 92.8 at round 3).

#### Phase 999.57: spec-discuss's log formats give every Advisor row a reason (DONE 2026-12-01)

**Goal:** [Captured for future planning] `skills/ai-kit-gsd-spec-discuss/references/log-formats.md:110` shows an Advisor outcome row with no reason, against its own rule at `:117` ("Advisor rows always say why"). Fix the example and re-judge the skill (its loop 44.1 rounds were used up). Seen by a phase 44.1 eval grader (2026-11-30).
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

**Delivered by:** Phase 44.2 plan 03, d5f9232 (2026-12-01): `references/log-formats.md`'s Advisor example row gives its reason; ai-kit-gsd-spec-discuss was re-judged in loop 44.2 (three rounds).

#### Phase 999.23: The spec-review checklist's open judge notes (DONE 2026-12-01)

**Goal:** [Captured for future planning] `ai-kit-spec-review-checklist` met the judge bar in loop 32.2, and
five medium notes stayed open; none blocked the bar. Each is fixed in the checklist's SKILL.md (or its evals),
with a doc-contract test in `tests/test_ai_kit_spec_review_checklist.py` where the fix is a stated rule, and the
skill keeps the bar in the re-judge of the phase that changes it:
(1) both judges: the audit-only paragraph allows persisting an in-context document to disk, which contradicts
Phase 1 step 1's Failure stop for inline input; one rule wins and the other goes;
(2) the description draws no line against its neighbours (`ai-kit-spec-review`, the orchestrator, and
`ai-kit-spec-review-fixer`); it says when to use the orchestrator or the fixer instead;
(3) the Workflow overview's phase order does not match the order a run follows;
(4) the plan checklist's superpowers-style bar (exact files, exact code, exact commands) is applied to every
framework, although plans in other frameworks are coarser; the bar follows the profile;
(5) no eval expects an Approved outcome; at least one eval passes a clean document and expects Approved;
(6) the 32.2 code review (WR-03): `evals/files/sample-review-report.md` lists
`$HOME/.claude/skills/commit-message/SKILL.md` under Files Read, so a reviewer could ground against a real home
file instead of `evals/files/commit-message-skill.md`; the line names the eval file (the fixer's copy of the same
report and its `design-good.md` carry the same home path), and the shape test's machine-path pattern catches
`$HOME/` once the deliberately bad design input is reworded. Deferred because any eval file change makes the
checklist's judged digest stale. *(checklist part DONE 2026-11-13: b2ef2fc names `evals/files/commit-message-skill.md`,
rewords the bad design input to `tools/commit-helper.sh` and leaves no home-rooted path under the checklist's
`evals/`; loop 32.2 round 2 (0297ec4) re-judged it at the bar. Fixer part DONE 2026-12-01: 26d6582 names
`evals/files/commit-message-skill.md` in the fixer's two copies, and the shape test's machine-path pattern
rejects `$HOME/` (plan 44.2-10).)*
The native judge alone raised (2) to (5). Phases 39-40 change the spec-review family but name only
`ai-kit-spec-review` and the fixer, so this entry is their natural home when either changes the checklist; a
promoted entry lands there. Found 2026-11-13 at the Phase 32.2 close-out (loop 32.2 round 1 verdicts).
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

**Delivered by:** Phase 44.2 plan 11 (2026-12-01): 82fa37f fixes the checklist's items (1) to (5) (the reviewer writes no file and the caller persists inline input; the description names `ai-kit-spec-review-fixer` and `ai-kit-spec-review` under Not for; the Workflow states the run order and Phase 2 is an ordered list; the plan bar follows the profile; `design-clean.md` and `plan-low-only.md` evals expect Approved), each pinned in `tests/test_ai_kit_spec_review_checklist.py`; item (6) was done by b2ef2fc (checklist) and 26d6582 (fixer).

#### Phase 999.48: curated-config's Step 0 consent question names every network read of the run (DONE 2026-11-29)

**Goal:** [Captured for future planning] Step 0 of ai-kit-gsd-curated-config asks consent naming raw GitHub, the npm registry, the git remote and the jev label call, while Step 1's `inventory` (since phase 17) also refreshes the catalog from its catalog services (models.dev, huggingface) and checks the jev endpoint, disclosed only at Step 1. Decide whether the one consent question covers those reads too, or why it does not, so a consenting owner is never surprised by a later network read. Seen by the phase 43 eval graders (2026-11-28).
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

**Delivered by:** Phase 44, loop 44 round 2 fix f8dce83 (2026-11-29): SKILL.md Step 0's consent question now names what Step 1's `inventory` reaches (the catalog services and the jev endpoint), and a no or no answer skips `inventory`; `references/docs-and-cascade.md` says the same, pinned in `tests/test_curated_config_flow_text.py`.

#### Phase 999.1: Config Doctor reachable from the setup wizard (DONE 2026-11-06)

**Goal:** [Captured for future planning] Config Doctor (v1.0 Phase 4) is a
standalone `textual` TUI reached only through `setup.py --config-doctor`; the
setup wizard (`tools/wizard_app.py`: housekeeping, Choose, Arrange, Review,
Done) never offers it, and `make doctor` runs the different status-line
doctor. Make Config Doctor reachable from the wizard (for example an entry on
the Done step, or a dedicated step) reusing the existing stdlib-only engine
(`config_doctor_checks.py` / `config_doctor_readers.py` /
`config_doctor_appliers.py`) and `config_doctor_app.py` screen, with no second
implementation. Coordinate with v1.3 Phase 23 C2 (per-host
status-line step); `worktree-context-tools-manager-plan1` no longer lands (2026-10-14). Candidate rows to add later: the Playwright MCP Chrome path
on Bazzite. Rewritten 2026-10-13 from the former "shared core for a CLI
variant" note, whose goal (engine not coupled to the TUI) is already met.
**Delivered by:** Phase 30.1 (completed 2026-11-06): `d` on the wizard's Done step opens the
doctor screen, one class shared with `--config-doctor` (FEAT-01, 30.1-VERIFICATION.md), and the
Playwright MCP Chrome path row shipped as the FEAT-06 owner decision.

**Moved 2026-10-13:** the host-split status line (former 999.4) was promoted to
v1.3 Phase 23 on branch `gsd/v1.3-curated-config-v2`; former 999.3 was removed
(resolved by v1.2 Phase 12; see git history).

#### Phase 999.18: Run the curated-config apply no-write guard on the gsd-core line in use (DONE 2026-11-06)

**Goal:** Make the live-project `apply` no-write guard of `make check-dogfood` (Phase 28, plan 28-04)
actually run instead of skipping on a gsd-core line outside `GSD_CORE_PREFIXES`.
**Delivered by:** quick task 261106-n8k (2026-11-06). The 1.20.0 `MODEL_PROFILES` and
`AGENT_TO_PHASE_TYPE` are value-equal to the 1.16.0 fixture; the prefix allowlist became a minimum-version
rule (`GSD_CORE_MIN_VERSION`, 1.16.0 or newer runs), so a gsd-core upgrade runs the guard and a real
incompatibility fails it. `check-dogfood` reports `3 attempted, 3 executed, 0 skipped`.

#### Phase 999.21: The cross-AI runner removes the temp directories it creates (DONE 2026-11-23)

**Goal:** [Captured for future planning] Every run of the cross-AI runner
(`skills/ai-kit-spec-review/references/cross-ai.mjs`, `makeTemp`) leaves an empty `cross-ai-*` directory, and
an indexed run an empty `xai-idx-*` directory, in the system temp folder; Phase 32's review and judge runs left
about 100 of them in a few hours. The runner removes each temp directory it created when the run ends, on
success, failure, timeout and signal alike, keeping any file it is told to keep elsewhere, and a runner
self-test case proves that a run leaves no new entry in its temp folder. The rendered project copy follows
through the template sync. Likely home: Phase 38 (runner hardening). Found 2026-11-07 at the Phase 32
close-out; until then the orchestrator moves the leftovers into the repository's `tmp/`.
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

**Delivered by:** Phase 38 criterion 5 (completed 2026-11-22, 38-VERIFICATION.md SC5 and R10): the code was
fixed in c535683 (2026-11-14); the self-test case `temp-dirs-gone` now proves that an ok run, a failed run and
a signalled run leave no `cross-ai-*` or `xai-idx-*` entry in the temp folder, and it passes.

#### Phase 999.5: Idle watchdog for the cross-AI runner (DONE 2026-11-23)

**Goal:** [Captured for future planning] The Phase 18 cross-AI runner
(`.planning/scripts/cross-ai.mjs`, rendered from the ai-kit-spec-review template) kills the
child's process group only at the overall deadline (outer `workflow.cross_ai_timeout` minus the
D-29 margin). A child that hangs without output burns the whole window. Add an opt-in idle
watchdog: kill the process group after N seconds with no stdout/stderr growth, then exit with the
existing status vocabulary (a `retry-later` or `fallback` action, never a new exit class). It needs
a self-test case and a default that is safe for slow, quiet models. Deferred by 18 D-43
(RUN-46, 2026-10-15): not required by SPEC R5/D-27, and the runner is the largest new code in
Phase 18.
**Requirements:** TBD
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

**Delivered by:** RUN-03 (Phase 38, completed 2026-11-22, 38-VERIFICATION.md R1 and R2): the opt-in
`--idle-timeout <seconds|default>` watchdog (default 900 s, judged) ends a silent lane's process group as a
timed-out attempt in the existing retry ladder, an execute lane's idle clock resets when the tree or commits
change, and the self-test cases idle-silent-ended, idle-slow-quiet-default and poll-* pass.

#### Phase 999.12: Runner and adapter cleanup after the Phase 25 reviews (DONE 2026-11-23)

**Goal:** [Captured for future planning] Cut what the Phase 25 code and ponytail reviews
(`25-REVIEW.md`) found unneeded or duplicated, with no behavior change:
- one "confirmed router" rule shared by Python's catalog `fallback_quota` and curated-config's
  `is_router`/`router_confirmed`/execute;
- a `quota_cycle` class from superpowers' `classify_dispatch_failure`, instead of three shell
  JSON parses in its SKILL;
- `plan_io.py` calls gsd-core's `buildAgentSkillsBlock` instead of re-implementing its
  skill-resolution rules;
- dead `runCli` state, the live-detection plumbing and the clamp helpers (IN-01, IN-03);
- the runner's embedded self-test harness (about 3,300 lines) moves to a sibling file that
  rendered copies do not carry;
- the lower user `cross_ai_timeout` is restored on cleanup (WR-05).

Success criteria when promoted: each change keeps the runner self-test, `make test` and
`make validate` green, and the template still renders a pristine copy.
**Requirements:** (none yet)
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

**Delivered by:** RUN-04 (Phase 38, completed 2026-11-22, 38-VERIFICATION.md R6 to R10): one confirmed-router
rule (`model_heuristics.router_statement`), the `quota_cycle` class, the self-test harness moved to
`cross-ai-selftest.mjs` (rendered copies do not carry it), `plan_io.py` calling gsd-core's
`buildAgentSkillsBlock`, and the dead `watchChunk` state removed (`clampCapS` and `clampAttemptTimeout` are live
and stay). The lower-timeout restore became a visible, tested before and after in the plan entry (38 D-17 to
D-22: its skill was removed in Phase 31).

#### Phase 999.13: Register workflow.cross_ai_retry with gsd-core so config-set accepts it (DONE 2026-11-23)

**Goal:** [Captured for future planning] Ship a gsd-core capability manifest that registers
`workflow.cross_ai_retry.*`, so `config-set workflow.cross_ai_retry.<key>` validates and writes the
key instead of the owner hand-editing `.planning/config.json` (Phase 25.1 D-02). Starting evidence
(25.1-RESEARCH.md Q2): gsd-core 1.17.0 composes federated capability config keys from
`capability.json` manifests under `$GSD_HOME/.gsd/capabilities/<id>/` (global) or
`<project>/.gsd/capabilities/<id>/` (project); a project-scope capability needs a consent record
keyed to the project's realpath and its bundle hash, or it stays discovered-but-inactive. Open:
the exact manifest fields, whether a list-typed key such as `hard_waits_s` is accepted, the
global versus project scope choice and the consent gate.
**Requirements:** (none yet)
**Plans:** 0 plans

Plans:

- [ ] TBD (promote with /gsd-review-backlog when ready)

**Delivered by:** superseded by CFG-03 (Phase 33, 33-VERIFICATION.md truth 7): gsd-core rejects non-GSD keys, so
no capability manifest was shipped; the runner reads `[runner.retry]` from ai-kit's own config (project over
user) and migrates the GSD block once, with 60 retry, TOML and migration self-test cases passing.
