# Phase 44: curated-config writes the agreed settings — Specification

**Created:** 2026-11-23
**Ambiguity score:** 0.23 (gate: ≤ 0.20) — gate missed by 0.03; requirement 7 is flagged and goes to the researcher; no dimension below its minimum
**Requirements:** 8 locked (requirement 7 is an assumption until the researcher answers)

## Goal

On a fixture project, curated-config writes the agreed profile, routing, models, effort, skills, graph flags and workflow
defaults through the project's `gsd-tools`, removes nothing it did not plan, runs the effort sync for the checkout and a worktree
session's launch directory, and sets (or records that GSD already has) the keys that make the plan checker read a plan again
after review amends it.

## Background

Requirements CUR-03, CUR-04, CUR-05, CUR-07, CUR-08, CUR-09 and LENS-03 (REQUIREMENTS.md) and the ROADMAP's Phase 44 criteria 1
to 8. Phase 43 (tagged docs, cascade, v1 records) comes first; Phase 39's role-keyed skill table is a dependency; Phase 39.2's
check on GSD branching names couples to the "branch per phase" default below.

**The owner's decisions (highest priority):**

- 2026-11-23, Phase 43 answers that this phase inherits: profile and routing stop being questions and become defaults written
  here; the one cross-AI execution confirmation stays here; `rigorous` and the cross-AI plan review choice stay reachable as plan
  edits (no existing feature removed).
- Owner rules: never remove an existing setting or feature; writes go through the project's `gsd-tools`; no write to `~/.claude`
  or any user-level config; every follow-up that changes a checkout is listed and approval-gated; jev is advisory and never
  gates, with a tested no-jev behavior on every path.
- The effort sync must also cover the launch directory of a worktree session (the owner's recorded rule: config-set plus
  `effort sync --apply`, also the launch dir's `.claude/agents`).

**Decided by own reasoning on 2026-11-23, the owner may overrule:** "branch per phase" writes `git.branching_strategy = "phase"`
and leaves `git.phase_branch_template` at GSD's default (a custom template that differs from the default is reported, never
rewritten), because the default template renders the names the fold flow creates. **Confirmed by the owner at the gate
(2026-11-23):** the effort sync is an approval-gated follow-up as `followups` already works, one approval covering both
directories.

**Live facts checked for this spec (2026-11-23, this machine, installed gsd-core 1.22.0):**

- Installed docs (`references/planning-config.md`): `git.branching_strategy` defaults to `"none"` and `git.phase_branch_template`
  to `"gsd/phase-{phase}-{slug}"`; `workflow.use_worktrees` defaults to `true`; GSD itself degrades to sequential execution when
  the current branch is ahead of `origin/HEAD` (a one-line "Worktree base mismatch" warning, restored by `worktree.baseRef:"head"`
  in `.claude/settings.local.json`), and a runtime whose `dispatch.isolation` is `none` with an explicit `true` fails closed
  (warning `W025`); `workflow.plan_check` defaults to `true`.
- `model-profiles.md` documents `dynamic_routing.enabled`, `escalate_on_failure`, `max_escalations` and `tier_models`; curated-config's
  `presets.py` already writes `dynamic_routing.*` for the adaptive profile and `recommend.py` writes
  `model_profile_overrides.<host>.<tier>`; jev is already used in `recommend.py`, `skills.py` and `skill_scan.py`.
- `graphify.enabled` and `graphify.auto_update` exist in `workflows/settings.md` and `bin/lib/graphify.cjs`
  (`references/planner-graphify-auto-update.md` describes the auto-update).
- `followups.py` holds `effort_sync_argv` and `EFFORT_SYNC_HOSTS = ("claude", "codex", "opencode")`, lists follow-ups in one block
  and runs nothing without approval; its notes say effort sync is not offered on a host with no `effort:` frontmatter or without a
  project-local gsd-core.
- The installed `plan-phase.md` mentions `--reviews` replanning but a grep found no line stating that the plan checker runs again
  after a review amends the plan (not read line by line).
- The `workflow_defaults.py` (60 lines) and `frontend_detect.py` (87 lines) exist; the plan `plan-set` and `apply` machinery
  (`plan_edit.py`, `apply.py`) is the write path.

**Open questions for the researcher (`gsd-phase-researcher`), not answered here:**
1. Does gsd-core 1.22.0 run the plan checker again after `--reviews` amends a plan and before execution, and which key (if any)
   controls it? Cite the installed docs by file and line (requirement 7).
2. Does every curated-config write already go through the project's `gsd-tools config-set` (requirement 1), or does any path
   write the file directly?
3. How is the launch directory of a worktree session found for the second effort sync (requirement 6)?

## Requirements

1. **The agreed profile, routing, models and effort are written through `gsd-tools` and nothing unplanned is removed (CUR-03)**:
   curated-config sets the balanced profile, `dynamic_routing.*`, the tier models and per-agent models and effort (classified with
   jev when present), every write through the project's `gsd-tools config-set`, with effort values validated against the host's
   allowed set; a setting it did not plan survives an apply.
   - Current: presets and `recommend` already derive these values; whether every write path uses `config-set` is open question 2.
   - Target: one write path, all through `gsd-tools`, with validation before the write.
   - Acceptance: a fixture config holding an unplanned key (for example `workflow.skip_discuss`) keeps it after apply; an invalid
     effort value is refused with its key named and nothing is written for it; a seam spy records only `config-set` calls (no
     direct file write); with jev absent the catalog or default effort is used and the run says so.

2. **The workflow defaults are written as agreed (CUR-04)**: UI phases and UI review are on only for a UI project; cross-AI
   execution asks one confirmation; `response_language` is English; `claude_md_path` names a real `AGENTS.md`; branch per phase
   writes `git.branching_strategy = "phase"` and leaves the template at GSD's default; `intel` is on; `workflow.use_worktrees`
   stays on unless the owner turns it off, and the plan states the cases where GSD itself turns it off, quoted from the installed
   docs (a branch ahead of `origin/HEAD` degrades to sequential; a runtime with `dispatch.isolation: none` and an explicit `true`
   fails closed).
   - Current: `workflow_defaults.py` writes the two UI flags; the other defaults are not all written.
   - Target: each default is a plan entry with its reason and its source label.
   - Acceptance: fixtures: a UI project gets both flags true and a non-UI project false; `claude_md_path` pointing at a missing
     file is refused; a project with a custom `phase_branch_template` gets the strategy written, the template untouched and a
     note that it differs from GSD's default; `use_worktrees` is never written `false` without an owner answer; the plan text for
     `use_worktrees` names both docs cases.

3. **Skills are assigned to GSD agents by responsibility through the role-keyed table (CUR-05)**: assignments come from the
   skills actually available on the host, using the shared role-keyed table of Phase 39; an unsorted skill is offered to
   `classify-skills` and never assigned by guess.
   - Current: `skills.py` resolves and proposes; the shared table exists from Phase 39.
   - Target: assignment reads the table and the host's skills only.
   - Acceptance: fixtures: a skill present on the host and in the table is assigned to the agent of its role; a skill absent from
     the host is never assigned; an unsorted skill appears in the classify offer and not in the assignments.

4. **Graphify flags are turned on when graphify is installed (CUR-07)**: with graphify installed curated-config writes
   `graphify.enabled` and `graphify.auto_update` true and says what each does (from the installed docs); without graphify it
   says so and writes neither; it never leaves the graph switched off without saying.
   - Current: no write for these keys.
   - Target: two plan entries with their effects and a visible note when graphify is absent.
   - Acceptance: fixtures: graphify present yields both keys true with the effect text; graphify absent yields no write and a
     note; a project that already sets `graphify.enabled = false` keeps it and the plan shows it as an owner choice, never
     overwritten.

5. **The lens wiring is proposed from the skills present (LENS-03)**: curated-config proposes the lens wiring for a target
   project from the skills actually present (`impeccable` only for a UI project, plugin skills only on runtimes that can load
   them); run on ai-kit itself it proposes no change to the wiring Phase 39 set.
   - Current: no lens proposal in curated-config.
   - Target: a proposal built from the role-keyed table and the host's skills, with `impeccable` gated by the UI detection.
   - Acceptance: fixtures: a UI project proposes `impeccable`, a non-UI one does not; a plugin skill on a runtime that cannot
     load it is not proposed; a run against a copy of ai-kit's own wiring proposes an empty change.

6. **The effort sync runs for the checkout and the worktree launch directory and reports stale agents (CUR-08)**: after effort
   settings are written, `effort sync --apply` runs for the checkout and for the launch directory of a worktree session, and the
   report names any agent file still carrying the old effort; a fixture with two agents directories proves it.
   - Current: `followups.effort_sync_argv` builds the call for one directory and runs nothing without approval.
   - Target: the follow-up block lists both directories (open question 3 finds the second) and a report of stale agent files.
   - Acceptance: a fixture with two agents directories: both syncs are listed, both run after approval, and an agent file left
     with the old effort is reported with its path; a host with no effort frontmatter or no project-local gsd-core is not offered.

7. **The plan checker reads an amended plan again, or the doc citation is recorded (CUR-09)** *(⚠ below minimum: open question 1
   decides; the planner treats it as an assumption)*: curated-config sets the GSD keys that make the plan checker read a plan
   again after review amends it and before execution, citing the installed docs; when GSD already does this by default it
   records the citation and writes nothing.
   - Current: not verified; the installed docs show only `workflow.plan_check` (default true).
   - Target: either a key set with a docs citation or a recorded citation with no write.
   - Acceptance: the plan's first task records the researcher's answer with a file-and-line citation as a dated amendment of
     this SPEC; a fixture config shows the result (keys set, or unchanged).

8. **Every changed SKILL.md meets the judge bar (JDG-04)**: `ai-kit-gsd-curated-config` SKILL.md carries new-shape evals and tests
   and passes the skill-judge loop.
   - Current: the skill carries 6 evals, none for the writes of this phase.
   - Target: the judged result has no critical or high finding, or grade B or better, and no regression beyond the judge's
     run-to-run variation.
   - Acceptance: the judge record meets the bar of AGENTS.md and `make check-dogfood` validates it; `evals.json` gains one eval
     each for the unplanned-key survival, the graphify flags and the two-directory effort sync.

## Boundaries

**In scope:**
- The writes of the agreed settings (profile, routing, models, effort, workflow defaults, skills, graphify flags, lens wiring),
  the effort sync follow-up for two directories, the plan-checker keys or their citation, docs, evals and the judge loop.

**Out of scope:**
- The cascade, the tagged-docs reader and the v1 records (Phase 43).
- Installing or updating GSD, `gsd update`, writes into `~/.claude` or any user-level config.
- Changing a custom `git.phase_branch_template` or turning `use_worktrees` off without the owner.
- Changing the shared jev client; the runner and lane code.

## Constraints

- Runtime code stays stdlib-only; every config write goes through the project's `gsd-tools` and none is a direct file write.
- Effort and model values are validated before any write; a rejected value writes nothing for it.
- jev is advisory with a tested no-jev behavior; only summaries go to jev.
- Tests use a fixture project, fake `gsd-tools` seams and a scratch HOME; no test touches a real host config.
- Every default carries its source label (installed docs, ai-kit seed or unverified).
- No machine-specific absolute path in skill text, tests or fixtures.

## Acceptance Criteria

- [ ] An unplanned config key survives an apply; an invalid effort value is refused with its key named; every write is a
  `config-set` call
- [ ] UI flags follow the UI detection; `claude_md_path` must be a real file; the branching strategy is written as `phase` with the
  template untouched and a differing custom template reported
- [ ] `use_worktrees` is never written `false` without an owner answer and its plan text names both GSD cases
- [ ] Skills are assigned by role from the host's skills only; an unsorted skill goes to the classify offer
- [ ] Graphify present: both keys true with their effects; absent: a note and no write; an owner `false` is kept
- [ ] The lens wiring is proposed from the skills present; ai-kit's own wiring yields an empty change
- [ ] Two agents directories both get the effort sync after approval and stale agent files are reported
- [ ] The plan-checker answer is recorded with a doc citation and the fixture config shows the result (⚠ assumption until then)
- [ ] The changed SKILL.md meets the judge bar of AGENTS.md

## Edge Coverage

**Coverage:** 34/35 applicable edges resolved (21 covered or backstop; 13 dismissed: 10 with the owner's approval of 2026-11-23, 3 R7 rows by the orchestrator after research on 2026-11-28) · 1 unresolved by rule (the R3 `unclassified` row, classified by the two R3 rows added after research). Amended 2026-11-28; was 26/33 with 7 unresolved.

| Category | Requirement | Status | Resolution / Reason |
|----------|-------------|--------|---------------------|
| adjacency | R1 | ✅ covered | R1 acceptance: an unplanned neighboring key survives an apply. |
| empty | R1 | 🧪 backstop | Held-out fixture: an empty plan writes nothing and exits 0. |
| ordering | R1 | 🧪 backstop | Held-out fixture: writes follow apply's `write_order` (amended 2026-11-28: not plan order), so `model_profile` is written before the `model_profile_overrides.*` keys that depend on it. |
| idempotency | R1 | 🧪 backstop | Held-out fixture: applying the same plan twice leaves the config bytes unchanged after the first apply. |
| concurrency | R1 | ⛔ dismissed | `gsd-tools` owns the file write and its locking; apply issues its calls one after another. |
| adjacency | R2 | 🧪 backstop | Held-out fixture: a project whose only frontend signal is a stylesheet in a docs folder follows the existing `frontend_detect` verdict, and the plan shows it. |
| empty | R2 | ✅ covered | R2 acceptance: a `claude_md_path` pointing at a missing file is refused. |
| encoding | R2 | 🧪 backstop | Held-out fixture: `response_language` is written as the literal value GSD documents for English, fixed at plan time. |
| ordering | R2 | ⛔ dismissed | The defaults are independent keys. |
| concurrency | R2 | ⛔ dismissed | One apply writes the defaults one after another. |
| unclassified | R3 | ⚠ UNRESOLVED | Edge unresolved by the shape probe (no shape cue matched the skill-assignment requirement); classified after research by the two rows added below (amendment 6). |
| adjacency | R3 | 🧪 backstop | (added 2026-11-28 after research) Held-out fixture: a host skill whose role maps to no GSD agent (`code_index`, `decision_helper`, `host_control`, `skill_judge`) is neither assigned nor offered to `classify-skills`, and a note names it. |
| empty | R3 | 🧪 backstop | (added 2026-11-28 after research) Held-out fixture: a host with no skills yields no role assignment and a note. |
| adjacency | R4 | ✅ covered | R4 acceptance: an owner-set `graphify.enabled = false` is kept and shown as an owner choice. |
| empty | R4 | ✅ covered | R4 acceptance: graphify absent writes nothing and prints a note. |
| encoding | R4 | ⛔ dismissed | Two boolean keys; no encoding semantics. |
| ordering | R4 | 🧪 backstop | Held-out fixture: `graphify.enabled` is written before `graphify.auto_update` (an explicit rank in apply's `write_order`, amendment 7). |
| adjacency | R5 | ✅ covered | R5 acceptance: a plugin skill on a runtime that cannot load it is not proposed. |
| empty | R5 | ✅ covered | R5 acceptance: ai-kit's own wiring yields an empty change. |
| ordering | R5 | ⛔ dismissed | The proposal is a set; order carries no meaning. |
| adjacency | R6 | 🧪 backstop | Held-out fixture: when the checkout is its own launch directory the sync runs once. |
| empty | R6 | ✅ covered | R6 acceptance: a host with no effort frontmatter or no project-local gsd-core is not offered. |
| encoding | R6 | 🧪 backstop | Held-out fixture: an agents directory path with spaces is passed as one argv item. |
| ordering | R6 | ⛔ dismissed | The checkout runs first and the launch directory second, a fixed order with no dependency. |
| idempotency | R6 | 🧪 backstop | Held-out fixture: a second sync after the first reports no stale agent file. |
| concurrency | R6 | ⛔ dismissed | The two syncs run one after another after one approval. |
| boundary | R7 | 🧪 backstop | (classified 2026-11-28 after research, amendment 1) Held-out fixture: a config with an owner-set `workflow.plan_check = false` keeps `false` after apply and the plan shows it as the owner's choice. |
| adjacency | R7 | 🧪 backstop | (classified 2026-11-28 after research, amendment 1) Held-out fixture: the unplanned neighbours `workflow.plan_bounce` and `workflow.plan_review_convergence` survive an apply unchanged. |
| empty | R7 | ✅ covered | (classified 2026-11-28 after research, amendment 1) R7 acceptance: a fixture config with no `workflow.*` keys gets no new key for R7, and the plan carries the citation note. |
| ordering | R7 | ⛔ dismissed | (classified 2026-11-28 after research, amendment 1) Planner, checker, revision loop, then execute is GSD's workflow order (`workflows/plan-phase.md` steps 8 to 13); curated-config writes no key for it. |
| precision | R7 | ⛔ dismissed | (classified 2026-11-28 after research, amendment 1) The revision-loop cap of 3 is a GSD constant (`plan-phase.md` "Revision Loop (Max 3 Iterations)"); no config key exists for it (`config-set plan_review.max_cycles` is refused). |
| concurrency | R7 | ⛔ dismissed | (classified 2026-11-28 after research, amendment 1) GSD runs the planner and the checker one after another; apply writes keys one after another. |
| adjacency | R8 | ⛔ dismissed | The judge loop is a process over files; no values touch. |
| empty | R8 | ⛔ dismissed | A skill with no change is not judged; the requirement names the changed one. |
| ordering | R8 | ⛔ dismissed | Judge rounds have no order semantics beyond the three-round cap of AGENTS.md. |

## Prohibitions (must-NOT)

**Coverage:** 5/5 applicable prohibitions resolved · 0 unresolved

| Prohibition (must-NOT statement) | Requirement | Status | Verification / Reason |
|----------------------------------|-------------|--------|------------------------|
| MUST NOT write any config except through the project's `gsd-tools config-set`, and MUST NOT remove a setting it did not plan | R1 | resolved | test (a seam spy records only `config-set` writes, plus `config-new-project` when the apply creates the config and read-only probes; the rollback's restore of apply's own backup after a failed write is the one sanctioned direct write, amendment 2; an unplanned key survives); wired-check descriptor left empty until plan time |
| MUST NOT write under `~/.claude` or any user-level config, and MUST NOT run `gsd update` or an installer | R2, R6 | resolved | test (a scratch-HOME run compares file modification times) and doc-contract; wired-check descriptor left empty until plan time |
| MUST NOT turn `workflow.use_worktrees` off, rewrite a custom `git.phase_branch_template`, or overwrite an owner-set graphify value without the owner | R2, R4 | resolved | test (R2 and R4 acceptance); wired-check descriptor left empty until plan time |
| MUST NOT run the effort sync without the owner's approval | R6 | resolved | test (no run before an approval token in the follow-up block); wired-check descriptor left empty until plan time |
| MUST NOT send code, config values or secrets to jev, and MUST NOT change today's behavior when jev is absent or low | R1 | resolved | test (a payload-recording seam and a no-jev fixture); wired-check descriptor left empty until plan time |

## Amendments (2026-11-28, after research)

Sources: `44-RESEARCH.md` (each fact with `path:line`) and the orchestrator's live checks on 2026-11-28 (the installed
gsd-core 1.22.0 under `.claude/gsd-core/`, a scratch project with a scratch HOME). These amendments fix the meaning for
planning; where they narrow a requirement's wording they say so.

1. **Requirement 7 (open question 1): GSD already re-reads an amended plan; curated-config records the citation and writes
   no new key.** `/gsd-plan-phase --reviews` skips only research (`workflows/plan-phase.md:346` "**Skip if:** `--gaps` flag or
   `--skip-research` flag or `--reviews` flag."); step 10, the plan checker, runs unless `--skip-verify` is passed or
   `plan_checker_enabled` is false (`:975`); in reviews mode the checker verifies that every actionable review finding is visible
   in the plan (`:1072` "**If Mode is reviews:** Read REVIEWS.md and verify each current actionable review finding is visible");
   the revision loop re-runs it (`:1274` "Spawn checker again (step 10)"); `/gsd-plan-review-convergence` replans through the
   same workflow (`workflows/plan-review-convergence.md:610`). The one key is `workflow.plan_check` (default `true`,
   `references/planning-config.md:285`; init alias `plan_checker` -> `workflow.plan_check`, `bin/lib/config.cjs:58`); no
   iteration-cap key exists (`config-set plan_review.max_cycles` is refused) and `workflows/execute-phase.md` has no second
   check. So requirement 7 takes its "recorded citation, no write" branch: the plan carries a note citing these lines, the
   presets' existing `workflow.plan_check: true` entry stays, and an owner-set `workflow.plan_check = false` is kept and shown
   as the owner's choice (a behaviour change: today the preset entry would overwrite it). The six requirement 7 edge rows are
   classified in the table above.
2. **Requirement 1 (open question 2): every config write already goes through gsd-tools.** v2 `apply` writes through
   `config_set_strict` (`apply.py` `_apply_config_writes`), the v1 commands through `gsd.config_set` (`cli.py`), and config
   creation through `config-new-project`. The one direct write of the target config is the rollback's restore of apply's own
   backup after a failed write. No direct path needs converting, so D-01's conversion clause has nothing to act on, and the v1
   commands stay as they are (their fate is the owner's v1 decision record). The acceptance "a seam spy records only
   `config-set` calls" reads: every write an apply sends to gsd-tools is `config-set`, plus `config-new-project` when the apply
   creates the config; read-only probes are allowed; no file is written directly except that rollback restore.
   gsd-tools accepts any effort string (`config-set effort.agent_overrides.gsd-executor BOGUS` printed `"updated": true`), so
   effort validation is new curated-config code. The allowed set is the installed gsd-core's (`bin/lib/model-resolver.cjs:957`
   `VALID_EFFORTS = ['minimal', 'low', 'medium', 'high', 'xhigh', 'max']`, plus `inherit` at `:963`); a value the host renders
   differently (`minimal` on claude is clamped to `low` by `bin/lib/model-catalog.cjs` `EFFORT_ARGV`) is accepted with a note
   naming the clamp, so every value `recommend` itself emits passes on every host. A rejected value refuses the whole apply
   before any write, with its key named (the existing all-or-nothing preflight), which satisfies "nothing is written for it";
   `plan-set` refuses it at edit time too.
3. **Requirement 6 (open question 3): the launch directory is the main checkout.** It is
   `dirname(git rev-parse --path-format=absolute --git-common-dir)`, which `host._linked_main_checkout` already computes
   (`None` when the checkout is the main checkout; then one sync). The second sync is `effort sync --apply --runtime <host>
   --config-dir <main checkout>/<host dir> --project-dir <checkout>` (the settings stay the checkout's). Both rows keep the id
   `effort_sync`, so one approval and one block fingerprint cover both. The stale report runs `effort sync --dry-run` for each
   directory after the applies: gsd-tools re-reads every agent file's `effort:` frontmatter and compares it with the config,
   and each `changes[]` entry is reported as `<agents dir>/<agent>.md` with its old and expected value (no frontmatter parser of
   curated-config's own).
4. **Requirement 1, profile and routing.** The default flow (MVP answer no, rigor `standard`) writes `model_profile =
   "balanced"`: the flow's `recommend --profile adaptive` becomes `--profile balanced`, and `adaptive` stays reachable through
   `plan-set plan:profile adaptive` and the `--profile` flag. The `standard` rigor also writes `dynamic_routing.enabled = true`,
   `dynamic_routing.escalate_on_failure = true`, `dynamic_routing.max_escalations = 1` and `dynamic_routing.tier_models.light`,
   `.standard`, `.heavy`, whose values are the catalog picks `recommend` already writes to
   `model_profile_overrides.<host>.<tier>`, so the first attempt runs the same models and only escalation changes
   (`references/model-profiles.md:167-208`; `config-set dynamic_routing.tier_models.light` was accepted live). Tier models are
   written only on a host that has per-tier model slots (codex, opencode, cursor); on claude and pi the `standard` rigor writes
   the routing flags without tier models and says routing picks no model there, because on claude tier models would outrank
   the balanced profile at the first spawn (planning finding, 2026-11-28). The `mvp` rigor
   (the owner's MVP answer) writes no routing; `rigorous` keeps its routing flags without tier models, because tier models
   outrank its phase shifts (`model-profiles.md:201-206`). "Classified with jev when present" is new code (only `changelog.py`
   calls jev today): jev advises the effort of each preset `effort.agent_overrides.<agent>` entry from a summary of the agent's
   purpose, choosing among the rigor's three tier defaults; only a confident answer is taken; without jev, on an error or a low
   answer the preset value stays and the plan says `effort decided by: default`.
5. **Requirement 2, the defaults.** `workflow_defaults.py` holds the v1 bundle (27 literal keys used only by the v1 command),
   not the two UI flags; v2 writes the UI flags through presets. The defaults are entries of the v2 `recommend` plan:
   `workflow.ui_phase` and `workflow.ui_review` mirror the UI detection in every rigor (the `mvp` literal `false` and the
   `rigorous` literal `true` for `ui_review` go; GSD's own default for both is `true`, so a non-UI project gets an explicit
   `false`); `response_language = "English"` (`planning-config.md:497`); `claude_md_path = "./AGENTS.md"` only when that file
   exists, else no entry and a note (gsd-tools does not check the file); `git.branching_strategy = "phase"`; `intel.enabled`
   as the rigor preset sets it (on for `standard` and `rigorous`; the owner's MVP answer keeps it off); `workflow.use_worktrees`
   gets no write and a note quoting `planning-config.md:42` and `:449`. Correction to the background: the two GSD cases are a
   branch ahead of `origin/HEAD` (GSD degrades to sequential; `worktree.baseRef:"head"` restores parallel execution) and a
   runtime with `dispatch.isolation: none` and an explicit `true` (fails closed, `W025`). The cross-AI execution confirmation
   is one question of the flow, passed through the existing `plan:cross-ai.exec` header edit.
6. **Requirements 3 and 5, the role to agent map.** No such map exists: `roles.py` is model and effort code, and family wiring
   comes from `skill_affinity.json`. A new table `SKILL_ROLE_AGENTS` in `roles.py` (D-04's module) maps `review_lens` ->
   `gsd-code-reviewer`; `edit_lens` -> `gsd-planner`, `gsd-plan-checker`; `ui_lens` -> `gsd-ui-researcher`, `gsd-ui-checker`,
   `gsd-ui-auditor`; every other role maps to no agent (a note names the skill). Each agent gets at most one skill per role:
   when its current `agent_skills` list already holds a skill of that role, nothing is proposed; otherwise the first present
   skill of that role in the table's row order is proposed. Proposals only add; a wired skill is never removed. ai-kit's own
   wiring then yields an empty change. The family wiring of `skill_affinity.json` stays (owner rule: no feature removed); the
   requirement 3 "assignments" are the role-table assignments, and a skill wired by a family but `unsorted` in the table is
   listed in the classify offer as well. A plugin skill is proposed only on a runtime that loads plugin skills: `claude` only
   (the skill scan reads plugin skills for claude only; other hosts unverified). This reading of requirement 3 beside the
   family wiring is the orchestrator's; the owner may overrule it.
7. **Write order.** Apply sorts its writes by `apply.write_order` (key family, unsets first, then key), not by plan order. The
   requirement 1 ordering backstop holds through it (`model_profile` sorts before `model_profile_overrides`); `write_order`
   gains an explicit rank so `graphify.enabled` is written before `graphify.auto_update` (requirement 4 ordering backstop).
8. **Graphify detection** is `which_fn("graphify")` at inventory time, recorded as an inventory project fact ("fixed at plan
   time"); the effect texts come from `workflows/settings.md:58-59` and `:457` and `references/planner-graphify-auto-update.md:9`,
   labelled as installed docs. New keys join the probed key set, never `MANAGED_KEYS` (a managed key is unset by reconcile on a
   freshly created config).
9. **Corrections to the background:** jev is called only in `changelog.py` today (not in `recommend.py`, `skills.py` or
   `skill_scan.py`); `evals.json` holds 9 evals, not 6; presets write `dynamic_routing.*` for the `rigorous` rigor, not for the
   adaptive profile.
10. **Not in this SPEC:** Phase 39's note that Phase 44 also generates a hook `--prepend-file` block with `capability-block`
    and carries a window to the runner (`39-CONTEXT.md:288-289`) is in no requirement here; it goes to the owner, unplanned.
11. **After plan review cycle 1 (2026-11-28; these refine amendments 2, 3, 5 and 6, and the plans carry them).**
    - Requirement 1: model values are validated too: the model-id shape check refuses a malformed value for
      `dynamic_routing.tier_models.*`, `model_profile_overrides.*` and `model_overrides.*` (key named, value not echoed, even
      with `--force`); the effort and model checks run before the strict encoder. An apply that would create the config refuses,
      naming the file, when the user-level GSD defaults hold the legacy migration trigger `config-new-project` would rewrite
      (no user-level write). Tier-model membership in `plan-set` (the slot's candidates) is planned but not yet in a plan
      (open after review).
    - Requirement 2 and 4: apply skips a planned `true` for `workflow.plan_check`, `graphify.enabled` or `graphify.auto_update`
      when the config it reads holds an owner `false` the plan did not see (for example copied from the user defaults when the
      config is created); `claude_md_path` uses one shared predicate (lexical `.planning` ancestor as the project root, a regular
      `AGENTS.md` whose realpath stays inside the project).
    - Requirement 3 and 5: every `agent_skills` list the plan writes keeps every current item in order; a list holding an item
      that is not a skill name (a path such as `.planning/lens-brief`) is a `keep` entry with no automatic role add; the plugin
      gate uses the config's `runtime` when one is set, else the host; `impeccable` is proposed only on a UI project. The
      ai-kit no-change check runs through the full plan: no existing item disappears and no lens-role item is added (family
      additions are allowed and listed).
    - Requirement 6: each sync target's host and `agents` folders must stay inside the realpath of their config root; an
      `--approve` that runs an effort row needs the block `--fingerprint`; the stale report gives each directory a status
      (`ok`, `stale`, `unverified`, `failed`): a codex row is always `unverified`, `read_failures` or claude's raw `failed`
      token give `unverified`, and `skipped` alone decides nothing (it also counts files already in sync); codex agent files are
      `<agent>.toml`.
    - Cycle 2 of the review left 25 HIGH findings open (`44-REVIEWS.md`); they may refine these points again.
12. **After plan review cycle 2 and its targeted fix pass (2026-11-28; the plans carry these).**
    - Requirement 1: `plan-set` checks a `dynamic_routing.tier_models.<tier>` value against the matching per-tier slot's
      candidates (`--force` pins another; a malformed value is refused even with `--force`); a dict model value is accepted only
      for codex slot overrides; an apply whose config file lies in a user-level config folder is refused; existing tier models
      are never unset, and a note says when routing uses tier models already in the config; jev effort advice is named in the
      Step 0 consent question and skipped on a decline or `--offline`.
    - Requirements 2 to 5: owner values are read the way GSD reads them (workstream file first, then the root config) and
      compared with what the inventory recorded, never with the plan row; an `agent_skills` list changed after the inventory
      refuses the apply, and a list a created config copied stays (`owner_kept`); `claude_md_path` refuses absolute values and
      `..` segments and checks the normalized join GSD uses.
    - Requirement 6: containment is against the realpath of the checkout and main-checkout roots; a target equal to the host's
      configured global config folder is refused; a dry run that reports a `reason` or a missing agents folder is `unverified`;
      codex `field: "model"` changes are not stale effort.

## Ambiguity Report

| Dimension          | Score | Min  | Status | Notes                                                                           |
|--------------------|-------|------|--------|---------------------------------------------------------------------------------|
| Goal Clarity       | 0.85  | 0.75 | ✓      | the agreed writes, the effort sync, the plan-checker keys                         |
| Boundary Clarity   | 0.75  | 0.70 | ✓      | Phase 43 owns reading and asking; no user-level writes                           |
| Constraint Clarity | 0.70  | 0.65 | ✓      | write-path verification and the launch directory left to the researcher          |
| Acceptance Criteria| 0.72  | 0.70 | ✓      | 9 pass/fail criteria; requirement 7 acceptance waits for research                 |
| **Ambiguity**      | 0.23  | ≤0.20| ⚠      | gate missed by 0.03; no dimension below its minimum                              |

Status: ✓ = met minimum, ⚠ = below minimum (planner treats as assumption)

## Interview Log

Run mode `interactive`, 1 question at the gate. jev was not asked: in the interactive path it screens only items the owner asks
it to screen. Rule: mvp-mode inactive, the best design wins over the smallest diff.

| Round | Perspective     | Question summary                                              | jev (advisory) | Decision locked |
|-------|-----------------|---------------------------------------------------------------|----------------|-----------------|
| 1     | Researcher      | What do the GSD docs and curated-config write today?          | none           | Defaults and keys read from the installed 1.22.0 docs; presets, followups and workflow defaults exist (Background) |
| 1     | Boundary Keeper | Branch per phase and the template                             | none           | Strategy `phase`, template left at GSD's default, a differing one reported (R2). Ledger. |
| 1     | Failure Analyst | CUR-09: does GSD re-run the plan checker after review?        | none           | Not visible in the installed docs: researcher open question 1 (R7) |
| gate  | Boundary Keeper | Effort sync: approval-gated follow-up or automatic?           | none           | Approval-gated follow-up, one approval for both directories (owner, 2026-11-23; R6) |
| gate  | Seed Closer     | Approve the flagged SPEC (0.23), edges and prohibitions?      | none           | Approved and committed flagged (owner, 2026-11-23): 10 dismissals, 16 covered or backstop rows, 7 unresolved, five prohibitions |

---

*Phase: 44-curated-config-writes-the-agreed-settings*
*Spec created: 2026-11-23*
*Next step: /gsd-discuss-phase 44 — implementation decisions (write path, second launch directory, lens proposal shape, graphify effects text)*
